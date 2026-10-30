#!/usr/bin/env python3


import panphon
import random
ft = panphon.FeatureTable()


MANNER_EFFORT = {
    'stop':      3,
    'affricate': 3,
    'fricative': 2,
    'nasal':     2,
    'approximant': 1,
    'liquid':    1,
    'vowel':     0,
}


def get_manner_from_features(features: dict) -> str:
    """
    Determine manner of articulation from panphon feature dictionary.
    Features are typically: syl, son, cons, cont, nas, etc.
    """
    # Check if vowel (syllabic and sonorant)
    if features.get('syl', 0) == 1:
        return 'vowel'
    
    # Check if nasal
    if features.get('nas', 0) == 1:
        return 'nasal'
    
    # Check if liquid (lateral or rhotic)
    if features.get('lat', 0) == 1 or features.get('rhy', 0) == 1:
        return 'liquid'
    
    # Check if approximant (sonorant but not nasal/liquid)
    if features.get('son', 0) == 1:
        return 'approximant'
    
    # Check if affricate (stop + continuant)
    if features.get('cont', 0) == 1 and features.get('delrel', 0) == 1:
        return 'affricate'
    
    # Check if fricative (continuant but not stop)
    if features.get('cont', 0) == 1:
        return 'fricative'
    
    # Default to stop (obstruent, non-continuant)
    return 'stop'


def segment_effort(ipa_word: str) -> float:
    """
    Compute an average effort score for the supplied IPA word.
    Higher numbers → more articulatory effort → harder to say.
    """
    # 1️⃣ Get feature dictionaries for each segment
    feature_dicts = ft.word_fts(ipa_word)

    if not feature_dicts:                     # empty string safety‑check
        return 0.0

    # 2️⃣ Determine manner and calculate effort for each segment
    total_effort = 0
    for features in feature_dicts:
        manner = get_manner_from_features(features)
        effort = MANNER_EFFORT.get(manner, 0)   # unknown manners → 0
        total_effort += effort

    # 3️⃣ Return the *average* effort per segment
    return total_effort / len(feature_dicts)


def sonority_score(ipa_word: str) -> float:
    """
    Calculate a sonority score based on Sonority Sequencing Principle (SSP).
    Returns a score where higher is better (fewer violations).
    SSP violations occur when sonority decreases within a syllable onset or increases in a coda.
    """
    feature_dicts = ft.word_fts(ipa_word)
    if not feature_dicts:
        return 0.0
    
    # Sonority hierarchy (higher number = more sonorous)
    # This is a simplified hierarchy; panphon has more detailed features
    SONORITY = {
        'vowel': 7,
        'liquid': 5,
        'nasal': 4,
        'approximant': 4,
        'fricative': 3,
        'affricate': 2,
        'stop': 1,
    }
    
    # Get manners for all segments
    manners = [get_manner_from_features(f) for f in feature_dicts]
    
    violations = 0
    i = 0
    while i < len(manners):
        # Find syllable boundaries (simplified: vowels mark syllable nuclei)
        if manners[i] == 'vowel':
            # Check onset (backwards from vowel)
            onset_start = i
            while onset_start > 0:
                if manners[onset_start - 1] == 'vowel':
                    break
                onset_start -= 1
            
            # Check for SSP violations in onset (should increase toward vowel)
            if onset_start < i:
                sonorities = [SONORITY.get(manners[j], 0) for j in range(onset_start, i)]
                # Check if sonority decreases (violation)
                for j in range(len(sonorities) - 1):
                    if sonorities[j] > sonorities[j + 1]:
                        violations += 1
            
            # Check coda (forward from vowel)
            coda_end = i + 1
            while coda_end < len(manners):
                if manners[coda_end] == 'vowel':
                    break
                coda_end += 1
            
            # Check for SSP violations in coda (should decrease from vowel)
            if i + 1 < coda_end:
                sonorities = [SONORITY.get(manners[j], 0) for j in range(i + 1, coda_end)]
                # Check if sonority increases (violation)
                for j in range(len(sonorities) - 1):
                    if sonorities[j] < sonorities[j + 1]:
                        violations += 1
            
            i = coda_end
        else:
            i += 1
    
    # Return negative violations (fewer violations = higher score)
    return -violations


def syl_complexity(ipa_word: str) -> float:
    """
    Calculate syllable complexity as the maximum consonant cluster length.
    Returns the length of the longest consonant cluster in the word.
    """
    feature_dicts = ft.word_fts(ipa_word)
    if not feature_dicts:
        return 0.0
    
    max_cluster = 0
    current_cluster = 0
    
    for features in feature_dicts:
        manner = get_manner_from_features(features)
        if manner != 'vowel':
            current_cluster += 1
            max_cluster = max(max_cluster, current_cluster)
        else:
            current_cluster = 0
    
    return float(max_cluster)


def ease_of_pronunciation(ipa):
    """
    Returns a composite score (higher = easier) for a single IPA word.
    The weighting is heuristic; feel free to tune per language.
    """
    # 1️⃣ Segmental effort (lower = easier)
    seg_eff = segment_effort(ipa)                 # 0‑3 range

    # 2️⃣ SSP violations (negative = harder)
    son_score = sonority_score(ipa)               # 0 or negative

    # 3️⃣ Phonotactic probability (log‑prob, higher = easier)
    #   – replace with a pre‑computed language model if you have one
    #   – here we just use a dummy constant for illustration
    phon_prob = -10.0                             # placeholder

    # 4️⃣ Max cluster length (lower = easier)
    max_cluster = syl_complexity(ipa)             # 0‑4+

    # Composite (you can adjust weights)
    composite = (
        -0.4 * seg_eff +
        0.3 * son_score +
        0.2 * phon_prob -
        0.1 * max_cluster
    )
    return composite

VOWELS = ['a','e','i','o','u']
ONSET  = ['p','b','t','d','k','g','m','n','s','z','l','r']
CODA   = ['p','t','k','m','n','s','l','r']

def rand_syllable():
    onset = random.choice([''] + ONSET)
    vowel = random.choice(VOWELS)
    coda  = random.choice([''] + CODA)
    return onset + vowel + coda

def make_username(syl_count=2):
    word = ''.join(rand_syllable() for _ in range(syl_count))
    score = ease_of_pronunciation(word)   # reuse the function from earlier
    return word, score


def rank_usernames(count=5, sample=20, min_syl=2, max_syl=5):
    """Keep the easiest `count` names from `sample` candidates."""
    syllables = range(min_syl, max_syl + 1)
    candidates = [make_username(random.choice(syllables)) for _ in range(sample)]
    return sorted(candidates, key=lambda item: -item[1])[:count]


if __name__ == "__main__":
    print(rank_usernames())
