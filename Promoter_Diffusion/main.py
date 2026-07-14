# main.py
import sys
from diffusion.ontology import ENZYME_ONTOLOGY

# 导入生成和评分模块
from diffusion.run_prod_diff_gpu import generate_sequences
from diffusion.predict_sequences import score_sequences

def cmd_generate(enzyme_name, num_samples):
    """生成命令：调用生成模块（基于酶名称）"""
    print("\n" + "="*60)
    print("   ProDiff - 序列生成模式（本体驱动）")
    print("="*60 + "\n")
    
    try:
        sequences, target_range = generate_sequences(
            enzyme_name=enzyme_name,
            num_samples=num_samples
        )
        
        print(f"\n{'='*60}")
        print(f"✓ 生成完成！")
        print(f"{'='*60}\n")
        print("💡 提示: 使用以下命令对生成的序列进行评分:")
        print(f"   python main.py score\n")
    except Exception as e:
        print(f"\n✗ 生成失败: {str(e)}\n")

def cmd_generate_by_class(class_id, num_samples):
    """生成命令：直接指定 Class ID 生成序列"""
    print("\n" + "="*60)
    print("   ProDiff - 序列生成模式（直接指定等级）")
    print("="*60 + "\n")
    
    try:
        sequences, target_range = generate_sequences(
            target_class_id=class_id,
            num_samples=num_samples
        )
        
        print(f"\n{'='*60}")
        print(f"✓ 生成完成！")
        print(f"{'='*60}\n")
        print("💡 提示: 使用以下命令对生成的序列进行评分:")
        print(f"   python main.py score\n")
    except Exception as e:
        print(f"\n✗ 生成失败: {str(e)}\n")

def cmd_score(input_file=None):
    """评分命令：调用评分模块"""
    print("\n" + "="*60)
    print("   ProDiff - 序列评分模式")
    print("="*60 + "\n")
    
    try:
        df = score_sequences(input_file=input_file)
    except Exception as e:
        print(f"\n✗ 评分失败: {str(e)}\n")

def main():
    """主函数：根据命令行参数执行不同操作"""
    if len(sys.argv) < 2:
        print_help()
        return
    
    command = sys.argv[1].lower()
    
    if command == "generate":
        # 生成命令: python main.py generate 酶名称 条目数
        if len(sys.argv) < 3:
            print("✗ 错误: 缺少酶名称参数")
            print("用法: python main.py generate <酶名称> [条目数]")
            print("示例: python main.py generate MIOX 20\n")
            return
        
        enzyme_name = sys.argv[2]
        num_samples = int(sys.argv[3]) if len(sys.argv) > 3 else 10
        cmd_generate(enzyme_name, num_samples)
    
    elif command == "class":
        # 直接指定 Class ID 生成: python main.py class Class_ID 条目数
        if len(sys.argv) < 3:
            print("✗ 错误: 缺少 Class ID 参数")
            print("用法: python main.py class <Class_ID> [条目数]")
            print("示例: python main.py class 2 20")
            print("说明: Class ID 范围为 1-8，1为最高强度，8为最低强度\n")
            return
        
        try:
            class_id = int(sys.argv[2])
        except ValueError:
            print(f"✗ 错误: 无效的 Class ID '{sys.argv[2]}'，必须是整数\n")
            return
        
        num_samples = int(sys.argv[3]) if len(sys.argv) > 3 else 10
        cmd_generate_by_class(class_id, num_samples)
    
    elif command == "score":
        # 评分命令: python main.py score [文件路径]
        input_file = sys.argv[2] if len(sys.argv) > 2 else None
        cmd_score(input_file)
    
    else:
        print(f"✗ 未知命令: {command}\n")
        print_help()

def print_help():
    """打印帮助信息"""
    print("\n" + "="*60)
    print("   ProDiff 本体驱动启动子设计系统")
    print("="*60 + "\n")
    print("可用命令:\n")
    print("1. 生成序列（本体驱动）")
    print("   python main.py generate <酶名称> [条目数]")
    print("   示例: python main.py generate MIOX 10")
    print("   说明: 根据酶的本体信息自动推荐强度区间并生成（默认10条）\n")
    
    print("2. 生成序列（直接指定等级）")
    print("   python main.py class <Class_ID> [条目数]")
    print("   示例: python main.py class 2 20")
    print("   说明: 直接指定目标强度等级 Class ID (1-8) 生成序列（默认10条）\n")
    
    print("3. 评分序列")
    print("   python main.py score [文件路径]")
    print("   示例: python main.py score generated_MIOX_20.txt")
    print("   说明: 对序列文件进行强度预测和分类，不指定文件时自动检测\n")
    
    print("强度等级说明:")
    print("   Class 1: ≥ 10.51 (极高强度)")
    print("   Class 2: ≥ 3.99  (高强度)")
    print("   Class 3: ≥ 1.52  (中高强度)")
    print("   Class 4: ≥ 0.57  (中等强度)")
    print("   Class 5: ≥ 0.22  (中低强度)")
    print("   Class 6: ≥ 0.08  (低强度)")
    print("   Class 7: ≥ 0.03  (极低强度)")
    print("   Class 8: < 0.03  (微弱强度)\n")
    
    print("可用酶列表:")
    available_enzymes = list(ENZYME_ONTOLOGY.keys())
    for enzyme in available_enzymes:
        info = ENZYME_ONTOLOGY[enzyme]
        class_range = info["design_constraints"]["class_range"]
        print(f"   - {enzyme}: Class {class_range[0]}-{class_range[1]} ({info['identity']})")
    print()

if __name__ == "__main__":
    main()
