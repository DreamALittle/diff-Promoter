import torch
import torch.nn as nn
import pandas as pd
import numpy as np
import os
from .ontology import get_class_range, ENZYME_ONTOLOGY

OUTPUT_DIR = "outputs"
MODEL_DIR = "models"
MODEL_PATH = os.path.join(MODEL_DIR, "transformer_best.pth")

# --- 1. 模型架构 (必须与你的训练代码一致) ---
class TransformerModel(nn.Module):
    def __init__(self, input_dim=4, d_model=128, nhead=8, num_layers=2, dropout=0.1):
        super(TransformerModel, self).__init__()
        self.embedding = nn.Linear(input_dim, d_model)
        self.pos_encoder = nn.Parameter(torch.zeros(1, 29, d_model))
        encoder_layers = nn.TransformerEncoderLayer(d_model, nhead, dim_feedforward=512, dropout=dropout, batch_first=True)
        self.transformer_encoder = nn.TransformerEncoder(encoder_layers, num_layers)
        self.fc = nn.Linear(d_model, 1)

    def forward(self, x):
        x = x.transpose(1, 2)
        x = self.embedding(x) + self.pos_encoder
        x = self.transformer_encoder(x)
        x = x.mean(dim=1)
        return self.fc(x)

# --- 2. 强度到等级的映射逻辑 (基于 Si_2.csv 数据分析) ---
def map_strength_to_class(strength):
    """
    根据 Si_2.csv 的数据分布进行分类
    Class 1 (高强度) -> Class 8 (低强度)
    """
    if strength >= 10.51: return 1
    elif strength >= 3.99: return 2
    elif strength >= 1.52: return 3
    elif strength >= 0.57: return 4
    elif strength >= 0.22: return 5
    elif strength >= 0.08: return 6
    elif strength >= 0.03: return 7
    else: return 8

# --- 3. 扫描核心逻辑 ---
def encode_window(seq):
    m = {'A':0, 'C':1, 'T':2, 'G':3}
    arr = np.zeros((4, 29))
    for i, b in enumerate(seq.upper()):
        if b in m: arr[m[b], i] = 1.0
    return arr

def scan_sequence(seq, model, device):
    seq_len = len(seq)
    if seq_len < 29: return 0.0, 0
    
    scores = []
    # 滑动窗口扫描
    for i in range(seq_len - 29 + 1):
        window = seq[i : i + 29]
        data = torch.tensor(encode_window(window)).unsqueeze(0).float().to(device)
        with torch.no_grad():
            score = model(data).item()
            scores.append(score)
            
    max_idx = np.argmax(scores)
    return scores[max_idx], max_idx

def predict_single_sequence(seq, model, device):
    """
    预测单个序列的强度（适用于29bp固定长度序列）
    
    Args:
        seq: DNA序列字符串
        model: Transformer模型
        device: 计算设备
    
    Returns:
        strength: 预测强度值
        class_id: 类别ID
    """
    if len(seq) < 29:
        return 0.0, 0
    
    data = torch.tensor(encode_window(seq)).unsqueeze(0).float().to(device)
    with torch.no_grad():
        strength = model(data).item()
    
    class_id = map_strength_to_class(strength)
    return strength, class_id

def score_sequences(input_file=None, output_file=None, enzyme_name=None):
    """
    对序列文件进行评分
    
    Args:
        input_file: 输入序列文件路径
        output_file: 输出结果文件路径（可选）
        enzyme_name: 酶名称（用于确定目标区间，可选）
    
    Returns:
        df: 包含评分结果的DataFrame
    """
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    
    # 加载模型
    model = TransformerModel().to(device)
    model.load_state_dict(torch.load(MODEL_PATH, map_location=device))
    model.eval()
    print(f"✓ 预测模型已加载: {MODEL_PATH}\n")
    
    # 读取输入文件
    if input_file is None:
        # 自动查找最新的 generated_*.txt 文件
        import glob
        txt_files = glob.glob(os.path.join(OUTPUT_DIR, "generated_*.txt"))
        txt_files.extend(glob.glob("generated_*.txt"))
        if not txt_files:
            raise FileNotFoundError("未找到生成的序列文件，请先运行生成命令")
        input_file = max(txt_files, key=os.path.getctime)
        print(f"📄 自动检测到序列文件: {input_file}\n")
    elif not os.path.exists(input_file) and os.path.dirname(input_file) == "":
        output_input_file = os.path.join(OUTPUT_DIR, input_file)
        if os.path.exists(output_input_file):
            input_file = output_input_file
    
    if not os.path.exists(input_file):
        raise FileNotFoundError(f"文件不存在: {input_file}")
    
    with open(input_file, 'r', encoding='utf-8') as f:
        sequences = [line.strip() for line in f if line.strip()]
    
    if not sequences:
        raise ValueError(f"文件 {input_file} 中没有有效序列")
    
    print(f"📋 读取到 {len(sequences)} 条序列\n")
    print(f"🚀 开始评分 {len(sequences)} 条序列...\n")
    
    # 评分
    results = []
    for idx, seq in enumerate(sequences, 1):
        strength, class_id = predict_single_sequence(seq, model, device)
        results.append({
            'Index': idx,
            'Sequence': seq,
            'Strength': round(strength, 4),
            'Predicted_Class': class_id,
            'Length': len(seq)
        })
    
    # 创建DataFrame
    df = pd.DataFrame(results)
    
    # 确定酶名称和目标区间
    if enzyme_name is None:
        # 从文件名推断
        basename = os.path.basename(input_file)
        if basename.startswith("generated_"):
            parts = basename.replace('.txt', '').split('_')
            if len(parts) >= 2:
                enzyme_name = parts[1]
    
    if enzyme_name and enzyme_name in ENZYME_ONTOLOGY:
        target_range = get_class_range(enzyme_name)
    else:
        enzyme_name = enzyme_name or "Unknown"
        target_range = [3, 4]  # 默认区间
    
    # 统计信息
    print(f"{'='*60}")
    print(f"[结果统计] {enzyme_name}")
    print(f"{'='*60}")
    print(f"总序列数: {len(df)}")
    print(f"平均强度: {df['Strength'].mean():.4f}")
    print(f"强度范围: [{df['Strength'].min():.4f}, {df['Strength'].max():.4f}]")
    print(f"\n类别分布:")
    class_dist = df['Predicted_Class'].value_counts().sort_index()
    for cls, count in class_dist.items():
        marker = " ← 目标区间" if target_range[0] <= cls <= target_range[1] else ""
        print(f"  Class {cls}: {count} 条{marker}")
    
    # 保存结果为 CSV
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    if output_file is None:
        output_file = os.path.join(OUTPUT_DIR, f"results_{enzyme_name}.csv")
    else:
        # 如果指定了输出文件但扩展名不是.csv，则改为.csv
        if not output_file.endswith('.csv'):
            output_file = output_file.rsplit('.', 1)[0] + '.csv'
        if not os.path.isabs(output_file) and os.path.dirname(output_file) == "":
            output_file = os.path.join(OUTPUT_DIR, output_file)
        else:
            output_dir = os.path.dirname(output_file)
            if output_dir:
                os.makedirs(output_dir, exist_ok=True)
    
    df.to_csv(output_file, index=False, encoding='utf-8-sig')
    print(f"\n✓ 评分结果已保存至: {output_file}")
    print(f"{'='*60}\n")
    print("✅ 评分完成！")
    
    return df

# --- 4. 批量处理与输出 ---
def main():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = TransformerModel().to(device)
    model.load_state_dict(torch.load(MODEL_PATH, map_location=device))
    model.eval()

    # 读取输入
    try:
        with open("candidate.txt", 'r') as f:
            sequences = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print("错误：未找到 candidate.txt 文件")
        return

    print(f"🚀 开始扫描 {len(sequences)} 条长序列...")
    
    results = []
    for seq in sequences:
        # 1. 预测强度
        max_strength, pos = scan_sequence(seq, model, device)
        
        # 2. 映射等级
        class_id = map_strength_to_class(max_strength)
        
        results.append({
            'Sequence': seq,
            'Max_Strength': round(max_strength, 4),
            'Best_Position': pos,
            'Class_ID': class_id,
            'Length':29
        })

    # 导出 Excel
    df = pd.DataFrame(results)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    output_file = os.path.join(OUTPUT_DIR, "candidate_result.xlsx")
    df.to_excel(output_file, index=False)
    print(f"✅ 处理完成！结果已保存至: {output_file}")
    print(df.head())

if __name__ == "__main__":
    main()
