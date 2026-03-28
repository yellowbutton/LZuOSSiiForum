import random,re

def random_english_word():
    """生成一个随机英语风格单词（最简版本）"""
    
    # 音节部件
    onsets = ["", "b", "bl", "br", "c", "ch", "cl", "cr", "d", "dr", "f", "fl", "fr", 
              "g", "gl", "gr", "h", "j", "k", "l", "m", "n", "p", "pl", "pr", "qu", 
              "r", "s", "sc", "sh", "sk", "sl", "sm", "sn", "sp", "st", "sw", "t", 
              "th", "tr", "v", "w", "wh", "y", "z"]
    
    vowels = ["a", "e", "i", "o", "u", "ai", "au", "ea", "ee", "ei", "ie", "oa", "oo", "ou"]
    
    codas = ["", "b", "ck", "d", "f", "g", "gh", "k", "l", "ld", "lf", "lk", "lm", 
             "lp", "lt", "m", "mp", "n", "nd", "ng", "nk", "nt", "p", "pt", "r", 
             "rd", "rk", "rm", "rn", "rp", "rt", "s", "sh", "sk", "sp", "ss", "st", 
             "t", "th", "v", "x", "z"]
    
    # 生成1-3个音节
    syllables = random.randint(1, 3)
    word = ""
    
    for i in range(syllables):
        # 选择音节部件
        onset = random.choice(onsets)
        vowel = random.choice(vowels)
        coda = random.choice(codas)
        
        # 确保不是空音节
        if not vowel:
            vowel = random.choice(["a", "e", "i", "o", "u"])
        
        # 组合音节
        syllable = onset + vowel + coda
        
        # 避免某些奇怪组合
        if len(syllable) > 6:
            syllable = syllable[:6]
        
        word += syllable
        
        # 在音节间添加可能的连接辅音
        if i < syllables - 1 and random.random() < 0.3:
            word += random.choice(["n", "m", "r", "l", "s"])
    
    # 确保单词长度合理
    if len(word) < 3:
        word += random.choice(["er", "le", "ing", "ed"])
    elif len(word) > 10:
        word = word[:10]
    
    # 应用简单规则
    word = word.replace("qq", "qu")
    word = re.sub(r"([aeiou])\1\1+", r"\1\1", word)  # 避免三个相同元音
    
    # 首字母大写
    return word
