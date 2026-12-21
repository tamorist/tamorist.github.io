"""Build articles/data.json from the raw lists written by fetch.py.

Usage:
  python3 fetch.py RAWDIR          # download note + Substack lists
  python3 update.py RAWDIR         # classify and write ../data.json

Classification is rule-based (series name and keywords in the title).
Hand corrections go in overrides.json, keyed by article id:
  {"n91d5dcac1515": {"themes": ["society"], "level": 1, "kind": "article"}}
Japanese/English pairs are listed in PAIRS below (Substack slug -> part of the note title).
"""
import json, re, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))

# --- series: (pattern, series label ja, series label en, themes, level) -----------------
# level: 1 = start here, 2 = standard, 3 = in depth
SERIES = [
    (r"地球のOSを書き換える|Rewriting the Planet", "地球のOSを書き換える", "Rewriting the Planet’s OS", ["proposal", "democracy"], 2),
    (r"限界の内側で、舵を取る|Steering Within Limits|^Why Now\?|^The Whole Idea|^The Proposal in Pictures|^絵で見る提案", "限界の内側で、舵を取る", "Steering Within Limits", ["proposal"], 1),
    (r"現代の貴族制", "現代の貴族制", "Modern aristocracy", ["democracy"], 2),
    (r"信仰なき時代を考える", "信仰なき時代を考える", "An age without faith", ["society"], 2),
    (r"気候裁判所から地球OSへ", "気候裁判所から地球OSへ", "From climate courts to a planetary OS", ["democracy", "economy"], 3),
    (r"外部性の檻", "外部性の檻", "The cage of externalities", ["economy", "society"], 3),
    (r"^生存の再設計|Survival Redesign|コンセプト説明文|Concept Narrative", "生存の再設計", "Survival Redesign", ["proposal", "democracy"], 3),
    (r"民主主義の情報改革|Information Reform for Democracy|Public Knowledge Circulation", "民主主義の情報改革", "Information reform for democracy", ["democracy"], 3),
    (r"脱炭素の国際協力案|International Cooperation Proposal for Decarbonization|Green Gain Economy", "脱炭素の国際協力案", "International decarbonisation cooperation", ["decarb", "justice"], 3),
    (r"気候不公正の解決|Resolving Climate Injustice|New Social Contract for a Sustainable", "気候不公正の解決", "Resolving climate injustice", ["justice"], 3),
    (r"脱成長の実装論|Implementation Theory of Degrowth|Designed Model Economy", "脱成長の実装論", "Implementing degrowth", ["economy"], 3),
    (r"脱成長の経済案|Degrowth Economic Proposal|Dual Value Economy|next form of money|Evaluate Shrinkage", "脱成長の経済案", "A degrowth economy", ["economy"], 3),
    (r"現代社会と気候変動", "現代社会と気候変動", "Modern society and climate change", ["society"], 2),
    (r"地球市民会議|持続可能世界の構築へ|Global Citizens", "地球市民会議", "Global Citizens’ Congress", ["democracy", "proposal"], 2),
    (r"CO2排出不均衡と政策", "CO2排出不均衡と政策", "Emission inequality and policy", ["justice"], 1),
    (r"気候正義への行動", "気候正義への行動", "Acting for climate justice", ["justice"], 2),
    (r"気候モデルを超えて|Democratic Risk Governance", "気候モデルを超えて", "Beyond climate models", ["science", "democracy"], 3),
    (r"気候危機の真実|Truth About Climate Change", "気候危機の真実", "The Truth About Climate Change", ["justice"], 1),
    (r"脱炭素への道", "脱炭素への道", "The road to decarbonisation", ["decarb"], 2),
    (r"with Grok|追加の考察等|Additional thoughts", "AIとの気候対話（Grok）", "Climate dialogue with Grok", ["proposal"], 2),
    (r"論点別対話|with ChatGPT|^Dialogue \d", "AIとの対話（ChatGPT）", "Dialogue with ChatGPT", ["proposal"], 2),
    (r"YouTube動画等|気候変動を観る", "気候変動を観る（動画紹介）", "Watching climate change (videos)", [], 1),
    (r"気候変動の未来", "気候変動の未来", "The future of climate change", ["science"], 1),
    (r"気候危機の構造", "気候危機の構造", "The structure of the climate crisis", ["society"], 2),
    (r"気候変動関連の情報発信", "気候変動関連の情報発信", "Climate communication", ["democracy", "society"], 2),
    (r"危機に直面する地球", "危機に直面する地球", "Earth in crisis", ["science"], 2),
]

# --- keyword themes for articles outside a series ---------------------------------------
KEYWORDS = [
    ("science", r"ティッピング|Tipping|AMOC|氷|海面|生物多様性|気候危機とは|全体像|相転移|加速|予測不可能|Unpredictab|科学者|メカニズム|戦争|War No One|猛暑"),
    ("justice", r"不均衡|富裕|正義|Justice|不公正|Injustice|格差|移住"),
    ("economy", r"経済|Econom|資本|Capital|脱成長|Degrowth|市場"),
    ("democracy", r"民主|Democra|ガバナンス|Governance|政治|Politic|パリ協定|Paris Agreement|憲章|Charter|制度|請願"),
    ("decarb", r"脱炭素|Decarboni|再エネ|エネルギー|化石燃料"),
    ("society", r"伝わらない|Get Through|宗教|信仰|偶像|Idol|分断|Division|防衛システム|Defense System|働き方|活動家|運動|Campaign|楽観論"),
    ("proposal", r"提案|提言|Proposal|設計|Design|再設計|Redesign|アプローチ|Approaches|呼びかけ|Call for"),
]

GUIDE = r"（Top）|\(Top\)|Top）|-- Top|目次|案内|Guide|Welcome|記事一覧|活動一覧|完全ガイド|はじめに|Small proposals$|Supplementary articles to the proposals|^気候変動解決のシステム変革対話|^気候変動の課題と解決議論|^独立記事/まとめ記事"
DOC = r"提案書|政策提言書|政策白書|白書|ホワイトペーパー|White Paper|ブリーフ|Brief|仕様書|方針書|Specification|Discussion Paper|補足資料|コンセプトブック|Concept Book|エグゼクティブサマリー|COP提出|COP Submission|政策文案|Policy Proposal|政策提案書|Open Letter|マニフェスト|アクションプラン"
START = r"【まずはこれから】|まとめ記事|概要版|ひと続きで読む|One Read|絵で見る|in Pictures|Welcome"
VIDEO = r"YouTube|動画|気候変動を観る"
DIALOGUE = r"with Grok|with ChatGPT|with AI|論点別対話|^Dialogue|追加の考察|Additional thoughts"

# --- Japanese/English pairs: Substack slug -> unique part of the note title --------------
PAIRS = {
    "steering-within-limits-the-proposal": "限界の内側で、舵を取る：提案の概説",
    "beyond-the-15c-illusion-how-rate": "「1.5℃」という幻想の裏で",
    "physical-reality-vs-political-reality": "（考察）「物理の現実」と「政治の現実」",
    "the-first-step-a-blueprint-and-the": "地球のOSを書き換える（8）",
    "why-climate-campaigns-keep-losing": "地球のOSを書き換える（7）",
    "scaling-without-a-world-government": "地球のOSを書き換える（6）",
    "not-sacrifice-but-gain-designing": "地球のOSを書き換える（5）",
    "giving-future-generations-a-voice": "地球のOSを書き換える（4）",
    "sas-a-cap-that-only-moves-one-way": "地球のOSを書き換える（3）",
    "planetary-os-the-big-picture": "地球のOSを書き換える（2）",
    "why-hasnt-all-this-effort-changed": "地球のOSを書き換える（1）",
    "why-now-civilization-has-reached": "限界の内側で、舵を取る：なぜ今なのか",
    "the-proposal-in-pictures": "絵で見る提案",
    "the-whole-idea-in-one-read": "ひと続きで読む",
    "building-another-world-politics": "もう一つの世界政治をつくる",
    "realistically-impossible-for-whom": "「現実には無理」は",
    "why-cant-humanity-stop-the-slide": "なぜ人類は、破局を止められないのか",
    "global-democratic-governance-charter": "世界市民ガバナンス憲章",
    "rewriting-the-planets-os-series-guide": "連載「地球のOSを書き換える」",
    "steering-within-limits-a-guide-to": "「限界の内側で、舵を取る」記事の案内",
    "the-war-no-one-is-fighting-counting": "誰も戦っていない戦争",
    "why-climate-change-fails-to-get-through": "気候変動が「伝わらない」理由",
    "the-idol-of-realism-why-modern-civilization": "現実主義という偶像",
    "rethinking-the-economic-rules-of": "脱炭素の経済ルールを問い直す",
    "beyond-the-structure-of-engineered": "仕組まれた分断の構造を越えて",
    "constructing-a-new-economic-and-political": "OSの構築（提案書の補足記事）",
    "policy-proposal-constructing-a-new": "OSの構築 ーー",
    "a-call-for-global-cooperation-toward-67b": "地球の物理的限界と未来世代の権利",
    "four-practical-approaches-to-a-sustainable": "持続可能世界への4つの実務的アプローチ",
    "the-defense-system-thwarting-climate": "「防衛システム」",
    "moving-the-paris-agreement-to-the": "パリ協定を「次のステージ」",
    "system-design-startup-composition": "システムデザイン・スタートアップ",
    "global-system-design-competition": "グローバル・システムデザイン・コンペティション",
    "shifting-economics-from-the-science": "経済を「分析の科学」から",
    "concept-narrative-sequel-implementation": "コンセプト説明文：続編",
    "concept-narrative-survival-redesign": "コンセプト説明文：生存のための再設計",
    "survival-redesign-a-blueprint-for": "生存のための再設計：資本主義2.0",
    "a-proposal-for-a-global-citizens-7d8": "地球市民会議の提案（3）",
    "a-proposal-for-a-global-citizens-aea": "地球市民会議の提案（2）",
    "a-proposal-for-a-global-citizens-0a5": "地球市民会議の提案（1）",
    "a-proposal-for-a-global-citizens": "地球市民会議の提案（Top）",
    "international-cooperation-proposal-7f3": "脱炭素の国際協力案（要約版・補足記事 2）",
    "international-cooperation-proposal-ad6": "脱炭素の国際協力案（要約版・補足記事 1）",
    "international-cooperation-proposal": "脱炭素の国際協力案（要約版・補足記事 Top）",
    "resolving-climate-injustice-summary": "気候不公正の解決（要約版・補足解説）",
    "implementation-theory-of-degrowth-b44": "脱成長の実装論（要約版・補足解説 4）",
    "implementation-theory-of-degrowth-dee": "脱成長の実装論（要約版・補足解説 3）",
    "implementation-theory-of-degrowth-384": "脱成長の実装論（要約版・補足解説 2）",
    "implementation-theory-of-degrowth": "脱成長の実装論（要約版・補足解説 1）",
    "degrowth-economic-proposal-summary-f35": "脱成長の経済案（要約版・補足記事 3）",
    "degrowth-economic-proposal-summary-881": "脱成長の実装論（要約版・補足解説 Top）",
    "degrowth-economic-proposal-summary-92b": "脱成長の経済案（要約版・補足記事 2）",
    "degrowth-economic-proposal-summary-659": "脱成長の経済案（要約版・補足記事 1）：",
    "the-next-form-of-money": "脱成長の経済案（要約版・補足記事 1-2）",
    "degrowth-economic-proposal-summary": "脱成長の経済案（要約版・補足記事 Top）",
    "declaration-of-unpredictability": "予測不可能宣言",
    "information-reform-for-democracy": "民主主義の情報改革（要約版・補足解説）",
    "a-policy-white-paper-democratic-risk": "【政策ホワイトペーパー】",
    "policy-brief-democratic-risk-governance": "【政策ブリーフ】",
    "urgent-proposal-transition-to-a-design": "【緊急提言】設計モデル型経済",
    "policy-proposal-summaryredesigning": "民主主義の情報改革（4-2）",
    "dual-value-economy-concept-book": "脱成長の経済案（8-3）",
    "proposal-for-the-establishment-of": "脱成長の経済案（8-2）",
    "green-gain-economy-gge-policy-proposal": "脱炭素の国際協力案（5-2）",
    "policy-white-paper-proposal-a-new": "気候不公正の解決（6-3）",
    "proposal-for-introducing-a-designed": "脱成長の実装論（10-2）",
    "proposal-global-citizens-congress": "地球市民会議の提案（3-2）",
    "welcome": "Welcome !!",
    "the-truth-about-climate-change-top": "気候危機の真実（Top）",
    "the-truth-about-climate-change-part-6c9": "【後編・実行】",
    "the-truth-about-climate-change-part-87d": "【中編・具体戦略】",
    "the-truth-about-climate-change-part": "【前編・警告】",
    "additional-thoughts-by-me-full-article": "追加の考察等（by 私）：全文",
    "additional-thoughts-by-me-summary": "追加の考察等（by 私）：まとめ",
    "climate-issue-discussion-with-grok-178": "気候対話 with Grok (まとめ)",
    "climate-dialogue-with-grok-13-15": "気候対話 with Grok (13-15)",
    "climate-dialogue-with-grok-9-12": "気候対話 with Grok (9-12)",
    "climate-dialogue-with-grok-5-8": "気候対話 with Grok (5-8)",
    "climate-dialogue-with-grok-1-4": "気候対話 with Grok (1-4)",
}

# Articles to feature under "Start here", in order (note key or Substack slug)
START_HERE = [
    "n6f31ff35f67f",                      # 【まずはこれから】気候危機の全体像
    "n91d5dcac1515",                      # 気候変動が「伝わらない」理由
    "why-climate-change-fails-to-get-through",
    "the-whole-idea-in-one-read",
    "the-war-no-one-is-fighting-counting",
]


PART_WORDS = {"前編": 1, "中編": 2, "後編": 3, "番外編": 4}


def part_of(e):
    """Place of a post within its series, read from the title: Top/guide = 0, (1) = 1, (4-2) = 4.02,
    前編/中編/後編/番外編 = 1/2/3/4, Part 2 = 2. Unnumbered posts get 50 (then ordered by publish time)."""
    t = e["title"]
    if re.search(r"[（(【\[][^）)】\]]*Top[）)】\]]", t) or e["kind"] == "guide":
        return 0
    if not e["series"]:
        return 50
    for w, n in PART_WORDS.items():
        if w in t:
            return n
    m = re.search(r"Part (\d+)", t) or re.search(r"[（(【\[](?:[^）)】\]]*?\s)?(\d+)(?:-(\d+))?[）)】\]]", t)
    if m:
        return int(m.group(1)) + (int(m.group(2)) / 100 if m.lastindex and m.lastindex >= 2 and m.group(2) else 0)
    return 50


def classify(a):
    t = a["title"]
    series = None
    themes, level = [], 2
    for pat, sja, sen, th, lv in SERIES:
        if re.search(pat, t, re.I):
            series = {"ja": sja, "en": sen}
            themes, level = list(th), lv
            break
    for th, pat in KEYWORDS:
        if re.search(pat, t, re.I) and th not in themes:
            if not series or len(themes) < 2:
                themes.append(th)
    if re.search(VIDEO, t):
        kind = "video"
    elif re.search(DIALOGUE, t, re.I):
        kind = "dialogue"
    elif re.search(GUIDE, t, re.I):
        kind = "guide"
    elif re.search(DOC, t, re.I):
        kind = "doc"
    else:
        kind = "article"
    if kind == "doc":
        level = 3
    if re.search(START, t, re.I) or kind == "guide":
        level = 1
    if not themes:
        themes = ["science"] if kind == "video" else ["proposal"]
    return series, themes[:3], level, kind


def main(raw):
    note = json.load(open(os.path.join(raw, "note_raw.json")))
    sub = json.load(open(os.path.join(raw, "substack_raw.json")))
    ov_path = os.path.join(HERE, "overrides.json")
    overrides = json.load(open(ov_path)) if os.path.exists(ov_path) else {}

    pair_of = {}
    for slug, frag in PAIRS.items():
        hits = [n for n in note if frag in n["title"]]
        if len(hits) != 1:
            print(f"! pair {slug}: {len(hits)} note matches for {frag!r}")
            continue
        pair_of[slug] = hits[0]["id"]
        pair_of[hits[0]["id"]] = slug

    out = []
    for a in note + sub:
        if a["src"] == "substack" and a["id"] in ("additional-thoughts-by-me", "climate-issue-discussion-with-grok") and (a.get("words") or 0) < 100:
            pass  # short link-only posts are still listed; they are guides
        series, themes, level, kind = classify(a)
        ex = a["excerpt"].strip()
        t0 = a["title"].strip()
        if ex.startswith(t0):
            ex = ex[len(t0):].strip()
        if ex == t0 or ex.lower() == t0.lower():
            ex = ""
        e = {
            "id": a["id"], "src": a["src"], "lang": a["lang"], "title": a["title"].strip(),
            "url": a["url"], "date": a["date"], "series": series, "themes": themes,
            "level": level, "kind": kind, "excerpt": ex[:160],
        }
        if a["id"] in pair_of:
            e["pair"] = pair_of[a["id"]]
        if a["id"] in START_HERE:
            e["start"] = START_HERE.index(a["id"]) + 1
        e.update({k: v for k, v in overrides.get(a["id"], {}).items() if k != "part"})
        out.append(e)
    # an English post with a Japanese original takes the original's classification
    by_id = {e["id"]: e for e in out}
    for e in out:
        if e["src"] == "substack" and e.get("pair") in by_id:
            ja = by_id[e["pair"]]
            for k in ("series", "themes", "level", "kind"):
                e[k] = ja[k]
            e.update({k: v for k, v in overrides.get(e["id"], {}).items() if k in ("series", "themes", "level", "kind")})
    # reading order: by day; within a day by part number (Top first), then publish time.
    # "o" is the rank in that order, so the page can sort without re-deriving it.
    ts = {a["id"]: a.get("ts", a["date"]) for a in note + sub}
    for e in out:
        e["_p"] = overrides.get(e["id"], {}).get("part", part_of(e))
        e.pop("part", None)
    out.sort(key=lambda e: (e["date"], e["_p"], ts[e["id"]], e["title"]))
    for i, e in enumerate(out):
        e["o"] = i
        del e["_p"]
    # "so" = order within the series. Normally the same as "o"; for series listed in
    # overrides "_series_top", the Top article comes first, then posts in the order the Top links them.
    tl_path = os.path.join(raw, "top_links.json")
    top_links = json.load(open(tl_path)) if os.path.exists(tl_path) else {}
    for e in out:
        if e["series"]:
            e["so"] = e["o"]
    for series, t in top_links.items():
        seq = [t["top"]] + t["links"]
        members = [e for e in out if e["series"] and e["series"]["ja"] == series]
        ranked = sorted(members, key=lambda e: (seq.index(e["id"]) if e["id"] in seq else len(seq), e["o"]))
        base = min(e["o"] for e in members)
        for i, e in enumerate(ranked):
            e["so"] = base + i
    out.reverse()
    dest = os.path.join(HERE, "..", "data.json")
    json.dump({"updated": max(e["date"] for e in out), "articles": out}, open(dest, "w"), ensure_ascii=False, indent=0)
    from collections import Counter
    print(len(out), "articles;", Counter(e["kind"] for e in out), Counter(t for e in out for t in e["themes"]), Counter(e["level"] for e in out), "pairs", len(pair_of) // 2)


if __name__ == "__main__":
    main(sys.argv[1])
