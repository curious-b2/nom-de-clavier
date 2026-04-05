#!/usr/bin/env python3
"""
Generate random usernames with flexible character‑set options and rule-based generators.

Usage examples:
  python username-generator.py -n 20 --mode mixed --min-len 6 --max-len 10
  python username-generator.py -n 5 --mode utf8 --min-len 3 --max-len 5 > names.txt
  python username-generator.py -n 15 --custom "abc123_-" --min-len 4
  python username-generator.py -n 10 --generator easy-to-read
  python username-generator.py -n 10 --generator easy-to-say
  python username-generator.py -n 10 --generator easy-to-say-unicode --mode utf8
"""

import argparse
import random
import sys
import string
import unicodedata
from typing import List, Callable, Set, Optional


def is_letter(char: str) -> bool:
    """
    Check if a character is a letter using Unicode properties.
    Uses unicodedata to identify letters across all scripts.
    """
    category = unicodedata.category(char)
    # Unicode categories: Lu (uppercase), Ll (lowercase), Lt (titlecase),
    # Lm (modifier), Lo (other letter), Nl (letter number)
    return category.startswith('L') or category == 'Nl'


def get_phonetic_class(char: str) -> Optional[str]:
    """
    Classify a character's phonetic type using Unicode properties and known patterns.
    
    Returns:
        - 'vowel': Vowel characters
        - 'consonant': Consonant characters (including clicks, ejectives, implosives)
        - 'semivowel': Semivowel/glide characters (y, w, etc.)
        - 'modifier': Diacritics, tone marks, combining marks
        - 'other': Other letter types
        - None: Not a letter
    
    Character Types in Linguistics:
        - Vowels: Sounds produced with open vocal tract (a, e, i, o, u, etc.)
        - Consonants: Sounds with constriction in vocal tract
          * Regular consonants: b, d, g, etc.
          * Clicks: Non-pulmonic consonants (ǀ, ǁ, ǃ, ǂ, ʘ) found in African languages
          * Ejectives: Consonants with glottalic egressive airstream
          * Implosives: Consonants with glottalic ingressive airstream
        - Semivowels/Glides: Can function as vowels or consonants (y, w)
        - Tones: Pitch variations (handled as modifiers in Unicode)
        - Modifiers: Diacritics that modify base characters
    
    Note: This is a best-effort classification. True phonetic classification
    requires language-specific knowledge, as the same character can represent
    different sounds in different languages. For example, 'y' can be a vowel
    in "gym" or a consonant in "yes".
    """
    if not is_letter(char):
        return None
    
    category = unicodedata.category(char)
    
    # Check for combining marks and modifiers
    if category in ('Mn', 'Mc', 'Me'):  # Mark, nonspacing/spacing/enclosing
        return 'modifier'
    
    # Latin script vowels (basic set, can be extended)
    # Note: Some languages use additional characters as vowels
    latin_vowels = {
        'a', 'e', 'i', 'o', 'u', 'A', 'E', 'I', 'O', 'U',
        'á', 'é', 'í', 'ó', 'ú', 'Á', 'É', 'Í', 'Ó', 'Ú',
        'à', 'è', 'ì', 'ò', 'ù', 'À', 'È', 'Ì', 'Ò', 'Ù',
        'â', 'ê', 'î', 'ô', 'û', 'Â', 'Ê', 'Î', 'Ô', 'Û',
        'ä', 'ë', 'ï', 'ö', 'ü', 'Ä', 'Ë', 'Ï', 'Ö', 'Ü',
        'ã', 'õ', 'ñ', 'Ã', 'Õ', 'Ñ',
        'å', 'Å', 'æ', 'Æ', 'ø', 'Ø',
    }
    
    # Semivowels/glides (can function as vowels or consonants)
    semivowels = {'y', 'Y', 'w', 'W', 'j', 'J'}
    
    # Click consonants (Unicode range for click letters in African languages)
    # These are found in various Unicode blocks for African scripts
    # Common click symbols: ǀ ǁ ǃ ǂ ʘ (IPA symbols)
    click_chars = {
        '\u01C0',  # LATIN LETTER DENTAL CLICK
        '\u01C1',  # LATIN LETTER LATERAL CLICK
        '\u01C2',  # LATIN LETTER ALVEOLAR CLICK
        '\u01C3',  # LATIN LETTER RETROFLEX CLICK
        '\u0298',  # LATIN LETTER BILABIAL CLICK
    }
    
    # Check for clicks first (they're consonants)
    if char in click_chars:
        return 'consonant'
    
    # Check for semivowels
    if char in semivowels:
        return 'semivowel'
    
    # Check for vowels
    if char in latin_vowels:
        return 'vowel'
    
    # For other scripts, we can use heuristics based on Unicode blocks
    # This is approximate - true classification needs language-specific data
    code_point = ord(char)
    
    # Common vowel ranges in various scripts (approximate)
    # Devanagari vowels: U+0904-U+0914, U+0960-U+0961
    # Arabic vowels: U+064E-U+0652 (diacritics), U+0648 (waw), U+064A (ya)
    # etc.
    
    # For now, if it's a letter and not classified above, treat as consonant
    # This is a simplification - in reality, classification is language-dependent
    if category.startswith('L'):
        # Default to consonant for unclassified letters
        # (most letters in most scripts are consonants)
        return 'consonant'
    
    return 'other'


def classify_characters(pool: List[str]) -> dict:
    """
    Classify all characters in a pool by their phonetic type.
    
    Returns a dictionary with keys: 'vowels', 'consonants', 'semivowels',
    'modifiers', 'other', 'non_letters'
    """
    classification = {
        'vowels': [],
        'consonants': [],
        'semivowels': [],
        'modifiers': [],
        'other': [],
        'non_letters': [],
    }
    
    for char in pool:
        ptype = get_phonetic_class(char)
        if ptype == 'vowel':
            classification['vowels'].append(char)
        elif ptype == 'consonant':
            classification['consonants'].append(char)
        elif ptype == 'semivowel':
            classification['semivowels'].append(char)
        elif ptype == 'modifier':
            classification['modifiers'].append(char)
        elif ptype == 'other':
            classification['other'].append(char)
        else:
            classification['non_letters'].append(char)
    
    return classification


def build_pool(mode: str, custom: str = "") -> List[str]:
    """Return a list of characters to draw from."""
    if custom:
        return list(custom)

    pools = {
        "mixed": string.ascii_letters + string.digits + "_-",
        "upper": string.ascii_uppercase,
        "lower": string.ascii_lowercase,
        "alpha": string.ascii_letters,
        "alphanum": string.ascii_letters + string.digits,
        "alphanum_": string.ascii_letters + string.digits + "_",
        "alphanum_-": string.ascii_letters + string.digits + "_-",
        "utf8": [
            chr(cp) for cp in range(0x0020, 0xFFFD)  # printable BMP, exclude control chars
            if not (0xD800 <= cp <= 0xDFFF)  # skip surrogate range
        ],
    }

    if mode not in pools:
        raise ValueError(f"Unknown mode '{mode}'. Available modes: {', '.join(pools)}")
    return pools[mode]


def generate_one(pool: List[str], length: int) -> str:
    """Create a single username of the given length."""
    return "".join(random.choice(pool) for _ in range(length))


def generate_random(pool: List[str], length: int) -> str:
    """Generate a completely random username from the pool."""
    return generate_one(pool, length)


def generate_easy_to_read(pool: List[str], length: int) -> str:
    """
    Generate a username that's easy to read by avoiding confusing characters.
    Removes: 0 (looks like O), 1 (looks like l/I), l (looks like 1/I), I (looks like 1/l),
    O (looks like 0), and other ambiguous characters.
    """
    # Characters that are commonly confused
    confusing_chars = {'0', 'O', 'o', '1', 'l', 'I', '5', 'S', 's', '2', 'Z', 'z'}
    
    # Filter out confusing characters from the pool
    readable_pool = [c for c in pool if c not in confusing_chars]
    
    # If filtering removed all characters, fall back to original pool
    if not readable_pool:
        readable_pool = pool
    
    return "".join(random.choice(readable_pool) for _ in range(length))


def generate_easy_to_say(pool: List[str], length: int) -> str:
    """
    Generate a username that's easy to pronounce using vowel-consonant patterns.
    Uses alternating patterns like CV (consonant-vowel) or CVC for better pronounceability.
    Uses basic ASCII vowel/consonant classification.
    """
    vowels = {'a', 'e', 'i', 'o', 'u', 'A', 'E', 'I', 'O', 'U'}
    consonants = set(string.ascii_letters) - vowels
    
    # Filter pool to only include letters (for pronounceability)
    letter_pool = [c for c in pool if c in string.ascii_letters]
    
    # If no letters in pool, fall back to random generation
    if not letter_pool:
        return generate_one(pool, length)
    
    # Build vowel and consonant pools from available letters
    available_vowels = [c for c in letter_pool if c in vowels]
    available_consonants = [c for c in letter_pool if c in consonants]
    
    # If we don't have both vowels and consonants, fall back to random
    if not available_vowels or not available_consonants:
        return generate_one(letter_pool, length)
    
    # Generate using CVC pattern (consonant-vowel-consonant) repeated
    username = []
    for i in range(length):
        if i % 3 == 0 or i % 3 == 2:  # Consonant positions
            username.append(random.choice(available_consonants))
        else:  # Vowel position
            username.append(random.choice(available_vowels))
    
    return "".join(username)


def generate_easy_to_say_unicode(pool: List[str], length: int) -> str:
    """
    Generate a username that's easy to pronounce using Unicode-based classification.
    Uses vowel-consonant patterns with support for full Unicode character sets.
    Handles clicks, semivowels, and other character types appropriately.
    """
    # Classify all characters in the pool
    classification = classify_characters(pool)
    
    # Use vowels and consonants (treat semivowels as consonants for pattern)
    available_vowels = classification['vowels']
    available_consonants = classification['consonants'] + classification['semivowels']
    
    # If no vowels or consonants, fall back to any letters
    if not available_vowels and not available_consonants:
        all_letters = (classification['vowels'] + classification['consonants'] +
                      classification['semivowels'] + classification['other'])
        if all_letters:
            return generate_one(all_letters, length)
        return generate_one(pool, length)
    
    # If we have consonants but no vowels, use consonants only
    if not available_vowels:
        return generate_one(available_consonants, length)
    
    # If we have vowels but no consonants, use vowels only
    if not available_consonants:
        return generate_one(available_vowels, length)
    
    # Generate using CVC pattern (consonant-vowel-consonant) repeated
    username = []
    for i in range(length):
        if i % 3 == 0 or i % 3 == 2:  # Consonant positions
            username.append(random.choice(available_consonants))
        else:  # Vowel position
            username.append(random.choice(available_vowels))
    
    return "".join(username)


def generate_usernames(
    count: int,
    min_len: int,
    max_len: int,
    pool: List[str],
    generator_func: Callable[[List[str], int], str] = generate_random,
) -> List[str]:
    """Generate `count` usernames respecting length bounds using the specified generator."""
    usernames = []
    for _ in range(count):
        length = random.randint(min_len, max_len)
        usernames.append(generator_func(pool, length))
    return usernames


# Registry of available generators
GENERATORS = {
    "random": generate_random,
    "easy-to-read": generate_easy_to_read,
    "easy-to-say": generate_easy_to_say,
    "easy-to-say-unicode": generate_easy_to_say_unicode,
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Random username generator with configurable character sets and rule-based generators."
    )
    parser.add_argument("-n", "--num", type=int, default=10,
                        help="Number of usernames to generate (default: 10)")
    parser.add_argument("--min-len", type=int, default=5,
                        help="Minimum username length (default: 5)")
    parser.add_argument("--max-len", type=int, default=12,
                        help="Maximum username length (default: 12)")
    parser.add_argument("--mode", choices=[
        "mixed", "upper", "lower", "alpha",
        "alphanum", "alphanum_", "alphanum_-", "utf8"
    ], default="mixed",
                        help="Predefined character set (default: mixed)")
    parser.add_argument("--custom", type=str, default="",
                        help="Custom character pool (overrides --mode)")
    parser.add_argument("--generator", choices=list(GENERATORS.keys()), default="random",
                        help="Generator strategy: random (default), easy-to-read, "
                             "easy-to-say (ASCII), easy-to-say-unicode (full Unicode)")
    parser.add_argument("-o", "--output", type=str,
                        help="Write results to a file instead of stdout")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.min_len > args.max_len:
        sys.exit("Error: --min-len cannot be greater than --max-len")

    try:
        pool = build_pool(args.mode, args.custom)
    except ValueError as e:
        sys.exit(str(e))

    generator_func = GENERATORS[args.generator]

    usernames = generate_usernames(
        count=args.num,
        min_len=args.min_len,
        max_len=args.max_len,
        pool=pool,
        generator_func=generator_func,
    )

    out_text = "\n".join(usernames)

    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(out_text + "\n")
            print(f"Wrote {len(usernames)} usernames to {args.output}")
        except OSError as exc:
            sys.exit(f"Failed to write file: {exc}")
    else:
        print(out_text)


if __name__ == "__main__":
    # Seed from system entropy for true randomness; you can set a fixed seed for reproducibility.
    random.seed()
    main()
