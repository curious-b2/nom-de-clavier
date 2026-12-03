# nom-de-clavier
A tool to generate semi-random usernames w/ configurable options.
NOTE:  LLM-generated code, human reviewed.

Uses UV for package management.

```
> uv run python main.py --help

usage: main.py [-h] [--gui] [--style {ipa,random,easy-to-read,easy-to-say,easy-to-say-unicode}] [-n NUM] [--min-syl MIN_SYL] [--max-syl MAX_SYL]
               [--sample SAMPLE] [--min-len MIN_LEN] [--max-len MAX_LEN] [--mode {mixed,upper,lower,alpha,alphanum,alphanum_,alphanum_-,utf8}]
               [--custom CUSTOM]

Generate usernames. Prints names by default; --gui opens a window.

options:
  -h, --help            show this help message and exit
  --gui                 Open the window instead of printing names
  --style {ipa,random,easy-to-read,easy-to-say,easy-to-say-unicode}
                        Generator style (default: ipa)
  -n, --num NUM         How many names to print or keep (default: 5 for ipa, 10 otherwise)
  --min-syl MIN_SYL     Minimum syllables for ipa (default: 2)
  --max-syl MAX_SYL     Maximum syllables for ipa (default: 5)
  --sample SAMPLE       IPA candidates to score before keeping the easiest (default: 20)
  --min-len MIN_LEN     Minimum length for non-ipa styles (default: 5)
  --max-len MAX_LEN     Maximum length for non-ipa styles (default: 12)
  --mode {mixed,upper,lower,alpha,alphanum,alphanum_,alphanum_-,utf8}
                        Character set for non-ipa styles (default: mixed)
  --custom CUSTOM       Custom characters for non-ipa styles; overrides --mode when set
```
