# ProDiff 启动子生成与评分

服务器或 Docker 容器中使用 `bash` 脚本运行。

## 目录结构

```text
.
├── main.py
├── requirements.txt
├── bash/
│   ├── install_requirements.sh
│   └── run_algorithm.sh
├── diffusion/
├── models/
│   ├── prod_diff_win_8g.pth
│   └── transformer_best.pth
└── outputs/
```

## 安装依赖

在项目根目录执行：

```bash
bash bash/install_requirements.sh
```

要求：

- 当前环境存在 `python` 命令
- 模型文件放在 `models/` 目录

## 快速测试

```bash
bash bash/run_algorithm.sh generate MIOX 2
bash bash/run_algorithm.sh score
bash bash/run_algorithm.sh class 2 2
bash bash/run_algorithm.sh score outputs/generated_class_2_2.txt
```

## 命令说明

### 按酶名称生成

```bash
bash bash/run_algorithm.sh generate <enzyme_name> [num_samples]
```

| 参数 | 说明 |
| --- | --- |
| `<enzyme_name>` | 酶名称，支持 `LAAD`、`MIOX`、`Ino1` | 支持的酶名称需要ontology.py中定义的酶名称保持一致，不一致会默认强度3生成。
| `[num_samples]` | 生成数量，可选，默认 `10` |

示例：

```bash
bash bash/run_algorithm.sh generate MIOX 20
```

输出：

```text
outputs/generated_MIOX_20.txt
```

### 按 Class 生成

```bash
bash bash/run_algorithm.sh class <class_id> [num_samples]
```

| 参数 | 说明 |
| --- | --- |
| `<class_id>` | 强度等级，范围 `1-8`，`1` 最高，`8` 最低 |
| `[num_samples]` | 生成数量，可选，默认 `10` |

示例：

```bash
bash bash/run_algorithm.sh class 2 20
```

输出：

```text
outputs/generated_class_2_20.txt
```

### 评分

```bash
bash bash/run_algorithm.sh score [input_file]
```

| 参数 | 说明 |
| --- | --- |
| `[input_file]` | 序列文件，可选；不填时自动查找最新的 `outputs/generated_*.txt` |

示例：

```bash
bash bash/run_algorithm.sh score
bash bash/run_algorithm.sh score outputs/generated_MIOX_20.txt
```

输出：

```text
outputs/results_MIOX.csv
```

## Class 等级

| Class | 强度 |
| --- | --- |
| 1 | `>= 10.51` |
| 2 | `>= 3.99` |
| 3 | `>= 1.52` |
| 4 | `>= 0.57` |
| 5 | `>= 0.22` |
| 6 | `>= 0.08` |
| 7 | `>= 0.03` |
| 8 | `< 0.03` |

## 输出文件

| 文件 | 说明 |
| --- | --- |
| `outputs/generated_<enzyme>_<num>.txt` | 按酶名称生成的序列 |
| `outputs/generated_class_<class>_<num>.txt` | 按 Class 生成的序列 |
| `outputs/results_<name>.csv` | 评分结果 |

评分结果字段：

```text
Index, Sequence, Strength, Predicted_Class, Length
```

## 常见问题

模型文件缺失时，确认：

```text
models/prod_diff_win_8g.pth
models/transformer_best.pth
```

评分不指定文件时，会自动查找：

```text
outputs/generated_*.txt
generated_*.txt
```
