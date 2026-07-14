import os
import math
import torch
import pandas as pd
import numpy as np
import torch.nn as nn
from einops import rearrange
from tqdm import tqdm
# 导入您的原始 ontology 文件，无需修改
from .ontology import get_class_range, ENZYME_ONTOLOGY

# ---------------------------------------------------------
# 模型定义 (保持与您原有结构一致)
# ---------------------------------------------------------
class LearnedSinusoidalPosEmb(nn.Module):
    def __init__(self, dim):
        super().__init__()
        self.weights = nn.Parameter(torch.randn(dim // 2))
    def forward(self, x):
        x = rearrange(x, 'b -> b 1')
        freqs = x * rearrange(self.weights, 'd -> 1 d') * 2 * math.pi
        return torch.cat((x, freqs.sin(), freqs.cos()), dim=-1)

class Block(nn.Module):
    def __init__(self, dim, dim_out, groups=8):
        super().__init__()
        self.proj = nn.Conv2d(dim, dim_out, 3, padding=1)
        self.norm = nn.GroupNorm(groups, dim_out)
        self.act = nn.SiLU()
    def forward(self, x, scale_shift=None):
        x = self.proj(x)
        x = self.norm(x)
        if scale_shift is not None:
            scale, shift = scale_shift
            x = x * (scale + 1) + shift
        return self.act(x)

class ResnetBlock(nn.Module):
    def __init__(self, dim, dim_out, *, time_emb_dim=None, groups=8):
        super().__init__()
        self.mlp = nn.Sequential(nn.SiLU(), nn.Linear(time_emb_dim, dim_out * 2)) if time_emb_dim else None
        self.block1 = Block(dim, dim_out, groups=groups)
        self.block2 = Block(dim_out, dim_out, groups=groups)
        self.res_conv = nn.Conv2d(dim, dim_out, 1) if dim != dim_out else nn.Identity()
    def forward(self, x, time_emb=None):
        scale_shift = None
        if self.mlp and time_emb is not None:
            time_emb = self.mlp(time_emb)
            time_emb = rearrange(time_emb, 'b c -> b c 1 1')
            scale_shift = time_emb.chunk(2, dim=1)
        return self.block2(self.block1(x, scale_shift=scale_shift)) + self.res_conv(x)

class Unet(nn.Module):
    def __init__(self, dim, channels=1, num_classes=17):
        super().__init__()
        self.init_conv = nn.Conv2d(channels, dim, 7, padding=3)
        time_dim = dim * 4
        self.time_mlp = nn.Sequential(LearnedSinusoidalPosEmb(dim), nn.Linear(dim + 1, time_dim), nn.GELU(), nn.Linear(time_dim, time_dim))
        self.label_emb = nn.Embedding(num_classes, time_dim)
        self.down = ResnetBlock(dim, dim * 2, time_emb_dim=time_dim)
        self.mid = ResnetBlock(dim * 2, dim * 2, time_emb_dim=time_dim)
        self.up = ResnetBlock(dim * 2, dim, time_emb_dim=time_dim)
        self.final_conv = nn.Conv2d(dim, channels, 1)
    def forward(self, x, time, classes):
        t = self.time_mlp(time) + self.label_emb(classes)
        x = self.init_conv(x)
        x = self.down(x, t)
        x = self.mid(x, t)
        x = self.up(x, t)
        return self.final_conv(x)

# ---------------------------------------------------------
# 配置与主程序
# ---------------------------------------------------------
MODEL_DIR = "models"
MODEL_PATH = os.path.join(MODEL_DIR, "prod_diff_win_8g.pth")
OUTPUT_DIR = "outputs"
TIMESTEPS = 200
IMAGE_SIZE = 29
device = "cuda" if torch.cuda.is_available() else "cpu"

# 扩散调度参数
betas = torch.linspace(0.0001, 0.015, TIMESTEPS).to(device)
alphas = 1. - betas
alphas_cumprod = torch.cumprod(alphas, axis=0)

def generate_sequences(enzyme_name=None, num_samples=10, output_file=None, target_class_id=None):
    """
    生成启动子序列
    
    Args:
        enzyme_name: 酶名称（可选，如果提供则从本体库获取目标区间）
        num_samples: 生成数量
        output_file: 输出文件路径（可选）
        target_class_id: 直接指定目标 Class ID（1-8），优先级高于 enzyme_name
    
    Returns:
        sequences: 生成的序列列表
        target_range: 目标类别区间
    """
    direct_class_mode = target_class_id is not None

    # 确定目标 Class ID
    if target_class_id is not None:
        # 直接使用指定的 Class ID
        if not (1 <= target_class_id <= 8):
            raise ValueError(f"无效的 Class ID: {target_class_id}，必须在 1-8 之间")
        target_range = [target_class_id, target_class_id]
        print(f"\n{'='*60}")
        print(f"[直接模式] 目标 Class ID: {target_class_id}")
        print(f"[生成任务] 直接生成 Class {target_class_id} 的序列")
    elif enzyme_name is not None:
        # 从本体库获取目标区间
        if enzyme_name not in ENZYME_ONTOLOGY:
            print(f"⚠ 警告: '{enzyme_name}' 不在本体库中，使用默认策略 [3, 4]")
        target_range = get_class_range(enzyme_name)
        target_class_id = target_range[0]  # 使用区间下界作为目标类别
        print(f"\n{'='*60}")
        print(f"[本体驱动] {enzyme_name} 建议强度区间: Class {target_range[0]}-{target_range[1]}")
        print(f"[生成任务] 目标 Class ID: {target_class_id}")
    else:
        raise ValueError("必须提供 enzyme_name 或 target_class_id 其中之一")
    
    print(f"[生成数量] {num_samples} 条序列")
    print(f"{'='*60}\n")
    
    # 加载模型
    model = Unet(dim=128, num_classes=17).to(device)
    if os.path.exists(MODEL_PATH):
        model.load_state_dict(torch.load(MODEL_PATH, map_location=device))
        print(f"✓ 扩散模型已加载: {MODEL_PATH}\n")
    else:
        raise FileNotFoundError(f"未找到扩散模型文件 {MODEL_PATH}")
    
    # 生成逻辑
    model.eval()
    generated_seqs = []
    
    with torch.no_grad():
        target_tensor = torch.tensor([target_class_id] * num_samples).to(device)
        cur_x = torch.randn((num_samples, 1, 4, IMAGE_SIZE)).to(device)
        
        for i in tqdm(reversed(range(TIMESTEPS)), desc="生成中"):
            t = torch.full((num_samples,), i, device=device).long()
            predicted_noise = model(cur_x, t, target_tensor)
            
            alpha = alphas[i]
            alpha_cp = alphas_cumprod[i]
            beta = betas[i]
            n = torch.randn_like(cur_x) if i > 0 else 0
            cur_x = (1 / torch.sqrt(alpha)) * (cur_x - ((1 - alpha) / torch.sqrt(1 - alpha_cp)) * predicted_noise) + torch.sqrt(beta) * n
        
        # 解码序列
        bases = ['A', 'C', 'T', 'G']
        for sample in cur_x:
            idx = torch.argmax(sample[0], dim=0)
            seq = "".join([bases[j] for j in idx])
            generated_seqs.append(seq)
    
    print(f"\n✓ 成功生成 {len(generated_seqs)} 条序列\n")
    
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # 保存到文件（仅序列）
    if output_file is None:
        # 根据生成模式确定文件名
        if direct_class_mode:
            # 直接指定 Class ID 模式
            output_file = os.path.join(OUTPUT_DIR, f"generated_class_{target_class_id}_{num_samples}.txt")
        else:
            # 本体驱动模式
            output_file = os.path.join(OUTPUT_DIR, f"generated_{enzyme_name}_{num_samples}.txt")
    elif not os.path.isabs(output_file) and os.path.dirname(output_file) == "":
        output_file = os.path.join(OUTPUT_DIR, output_file)
    else:
        output_dir = os.path.dirname(output_file)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        for seq in generated_seqs:
            f.write(seq + '\n')
    
    print(f"✓ 结果已保存至: {output_file}")
    
    return generated_seqs, target_range

if __name__ == "__main__":
    TARGET_ENZYME = "MIOX"
    
    # 适配逻辑：直接调用您 ontology 中的函数
    # 该函数返回 [min_class, max_class]
    target_range = get_class_range(TARGET_ENZYME)
    target_class_id = target_range[0] # 默认使用区间下界
    
    print(f"\n[本体驱动] {TARGET_ENZYME} 建议强度区间: {target_range}")
    print(f"[生成任务] 目标 Class ID: {target_class_id}")

    # 模型加载
    model = Unet(dim=128, num_classes=17).to(device)
    if os.path.exists(MODEL_PATH):
        model.load_state_dict(torch.load(MODEL_PATH, map_location=device))
        print(f"模型已加载: {MODEL_PATH}")

    # 生成逻辑
    model.eval()
    with torch.no_grad():
        num_gen = 20
        target_tensor = torch.tensor([target_class_id] * num_gen).to(device)
        cur_x = torch.randn((num_gen, 1, 4, IMAGE_SIZE)).to(device)
        
        for i in tqdm(reversed(range(TIMESTEPS))):
            t = torch.full((num_gen,), i, device=device).long()
            predicted_noise = model(cur_x, t, target_tensor)
            
            alpha = alphas[i]
            alpha_cp = alphas_cumprod[i]
            beta = betas[i]
            n = torch.randn_like(cur_x) if i > 0 else 0
            cur_x = (1 / torch.sqrt(alpha)) * (cur_x - ((1 - alpha) / torch.sqrt(1 - alpha_cp)) * predicted_noise) + torch.sqrt(beta) * n
        
        # 解码序列
        def decode(one_hot):
            bases = ['A', 'C', 'T', 'G']
            idx = torch.argmax(one_hot[0], dim=0)
            return "".join([bases[j] for j in idx])

        results = [{"Sequence": decode(sample), "Enzyme": TARGET_ENZYME, "Class": target_class_id} for sample in cur_x]
        
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        output_name = os.path.join(OUTPUT_DIR, f"ontology_{TARGET_ENZYME}_results.csv")
        pd.DataFrame(results).to_csv(output_name, index=False)
        print(f"任务完成！结果已保存: {output_name}")
