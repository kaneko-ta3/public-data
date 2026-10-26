# 郵便番号データを作る（public-data/zip/）
#
# 日本郵便の公開データを県ごとの小さいJSONに分けて、このリポの zip/ に書き出します。
# 読む側（印刷マンなど）は住所に出てくる県の分だけを読むので、12万行を一度に読むことはありません。
#
#   元データ（手でダウンロードして同じフォルダに置く）
#     utf_ken_all.csv  … 住所の郵便番号（1レコード1行、UTF-8）
#                         https://www.post.japanpost.jp/service/search/zipcode/download/utf-zip.html
#     JIGYOSYO.CSV     … 事業所の個別郵便番号（Shift_JIS）
#                         https://www.post.japanpost.jp/service/search/zipcode/download/office/index-zip.html
#
#   使い方
#     python build_zip_data.py <元データのフォルダ> <出力先 zip>
#
# 郵便番号の変更はめったにないので、年に1〜2回作り直せば十分です。

import csv, json, os, re, sys
from collections import defaultdict

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)

PREFS = ["北海道","青森県","岩手県","宮城県","秋田県","山形県","福島県","茨城県","栃木県","群馬県",
         "埼玉県","千葉県","東京都","神奈川県","新潟県","富山県","石川県","福井県","山梨県","長野県",
         "岐阜県","静岡県","愛知県","三重県","滋賀県","京都府","大阪府","兵庫県","奈良県","和歌山県",
         "鳥取県","島根県","岡山県","広島県","山口県","徳島県","香川県","愛媛県","高知県","福岡県",
         "佐賀県","長崎県","熊本県","大分県","宮崎県","鹿児島県","沖縄県"]
PC = {p: i + 1 for i, p in enumerate(PREFS)}

# 町域の「全部」を表す書き方。町名としては空にします
BLANK = re.compile(r"^(以下に掲載がない場合|.+の次に番地がくる場合|.+一円)$")
PAREN = re.compile(r"^(.*?)（(.*)）$")

def split_town(t):
    t = t.strip()
    if BLANK.match(t):
        return "", ""
    m = PAREN.match(t)
    if m:
        return m.group(1), m.group(2)
    return t, ""

ken = defaultdict(lambda: defaultdict(list))   # pc -> city -> [[zip, town, note]]
zip3 = defaultdict(set)
cities = set()
n = 0
with open(os.path.join(src, "utf_ken_all.csv"), encoding="utf-8", newline="") as f:
    for r in csv.reader(f):
        pref, city, town, z = r[6], r[7], r[8], r[2]
        pc = PC[pref]
        tw, note = split_town(town)
        row = [z, tw] + ([note] if note else [])
        if row not in ken[pc][city]:
            ken[pc][city].append(row)
        zip3[z[:3]].add(pc)
        cities.add((pc, city))
        n += 1

biz = defaultdict(lambda: defaultdict(list))   # pc -> city -> [[zip, town, banchi, name]]
m = 0
with open(os.path.join(src, "JIGYOSYO.CSV"), encoding="cp932", newline="") as f:
    for r in csv.reader(f):
        name, pref, city, town, banchi, z = r[2], r[3], r[4], r[5], r[6], r[7]
        pc = PC[pref]
        biz[pc][city].append([z, town, banchi, re.sub(r"[　 ]+", " ", name).strip()])
        zip3[z[:3]].add(pc)
        cities.add((pc, city))
        m += 1

for pc, cs in ken.items():
    with open(os.path.join(out, "p%02d.json" % pc), "w", encoding="utf-8") as f:
        json.dump(cs, f, ensure_ascii=False, separators=(",", ":"))
for pc, cs in biz.items():
    with open(os.path.join(out, "b%02d.json" % pc), "w", encoding="utf-8") as f:
        json.dump(cs, f, ensure_ascii=False, separators=(",", ":"))

ver = sys.argv[3] if len(sys.argv) > 3 else ""
index = {
    "ver": ver,
    "prefs": PREFS,
    "zip3": {k: sorted(v) for k, v in sorted(zip3.items())},
    "cities": sorted([[pc, c] for pc, c in cities]),
}
with open(os.path.join(out, "index.json"), "w", encoding="utf-8") as f:
    json.dump(index, f, ensure_ascii=False, separators=(",", ":"))

print("住所", n, "件 / 事業所", m, "件 / 市区町村", len(cities), "/ 3桁", len(zip3))
