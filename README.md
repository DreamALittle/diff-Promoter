# Ontology-Guided Promoter Generation

This folder contains the minimal runnable deployment version of the promoter generation algorithm.

The system can:

- identify an enzyme from a protein sequence or FASTA file;
- reuse local enzyme ontology knowledge when the EC number already exists;
- search enzyme knowledge when the EC number is new;
- recommend a promoter strength class;
- generate promoter sequences;
- score generated promoter sequences.

## Installation

Run the following command inside the `deploy` folder:

```powershell
python -m pip install -r requirements.txt
```

## Configuration

Edit `config.json` before running protein-sequence based generation:

```json
{
  "deepseek": {
    "api_key": "YOUR_DEEPSEEK_API_KEY",
    "model": "deepseek-chat",
    "base_url": "https://api.deepseek.com/chat/completions",
    "timeout_seconds": 90
  },
  "uniprot": {
    "base_url": "https://rest.uniprot.org/uniprotkb/search",
    "timeout_seconds": 30,
    "result_limit": 3
  },
  "generation": {
    "default_num_samples": 10
  }
}
```

`deepseek.api_key` is required for automatic enzyme identification from protein sequences.

## Generate promoters from a protein FASTA file

The FASTA file should contain only one protein record.

```powershell
python main.py protein .\protein.fasta 10
```

The last argument is the number of promoter sequences to generate. If it is omitted, the value of `generation.default_num_samples` in `config.json` is used.

## Generate promoters from a direct protein sequence

```powershell
python main.py protein "MTEDNIAPITSVKVVTDKCTYKDNELLTKYSYENAVVTKTASGRFDVTPTVQDYVFKLDL" 10
```

## Generate promoters from a known enzyme name

```powershell
python main.py generate MIOX 10
python main.py generate Ino1 10
python main.py generate LAAD 10
```

## Generate promoters by promoter strength class

Class IDs range from 1 to 8. Class 1 is the strongest promoter class, and Class 8 is the weakest.

```powershell
python main.py class 4 10
```

## Score generated promoters

Score the latest generated promoter sequences:

```powershell
python main.py score
```

Score a specified sequence file:

```powershell
python main.py score .\outputs\result.txt
```

## Output files

All outputs are written to the `outputs` folder:

- `outputs/result.txt`: generated promoter sequences. This file is overwritten on each generation run.
- `outputs/result_score.txt`: promoter scoring results in CSV format. This file is overwritten on each scoring run.
- `outputs/infrence.txt`: generation and protein-analysis logs. Scoring does not write to this file.

## Command help

```powershell
python main.py
```
