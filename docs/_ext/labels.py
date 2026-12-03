"""Chinese display names for the English labels used in config files (configs/*.yaml stay in English).
Unknown labels are shown as they are."""
ZH = {
    'v3 (in use)': 'v3 现行', 'v4 (candidate)': 'v4 候选',
    'v3 (in use, frozen)': 'v3 现行（冻结）', 'v4 (candidate, point-in-time picks)': 'v4 候选（时点选股）',
    'v3 rules + fixed picks (hindsight)': 'v3 规则 · 固定代表股（事后挑选）', 'v3 rules + point-in-time picks': 'v3 规则 · 时点选股',
    'v4 rules + fixed picks (hindsight)': 'v4 规则 · 固定代表股（事后挑选）', 'v4 rules + point-in-time picks (= v4)': 'v4 规则 · 时点选股（即 v4）',
}

def zh(label):
    return ZH.get(label, label)
