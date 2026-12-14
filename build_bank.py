from listening import listening
import json, random, re
from pathlib import Path

ROOT = Path(__file__).parent
# Every row contains a scene, contextual vocabulary tasks, dialogue tasks, and situation-specific notice metadata.
# Columns in vocabulary/dialogues: Japanese stem | answer | distractor | distractor | Indonesian explanation.
raw = """konbini|コンビニ|コンビニのサービス|レジ|店員|商品|支払い|受け取り
レジで、お金を（　）。|払います|借ります|洗います|払う berarti membayar.
買った物を入れる（　）が必要です。|袋|切符|鍵|袋 adalah kantong untuk barang.
買い物の後、店員から（　）をもらいました。|レシート|地図|薬|レシート adalah struk pembayaran.
店員：袋はご利用ですか。客：（　）|はい、一枚お願いします。|はい、駅までです。|はい、薬を飲みます。|Meminta satu kantong.
店員：お弁当を温めますか。客：（　）|はい、お願いします。|いいえ、まだ開いています。|ここで働いています。|Menanggapi tawaran menghangatkan bento.
客：カードで払えますか。店員：（　）|はい、使えます。|はい、食べられます。|はい、昨日です。|Menjawab pertanyaan tentang metode pembayaran.
train|駅|駅の案内|改札口|駅員|電車|出発|乗車
電車に乗る前に（　）を買いました。|切符|切手|野菜|切符 adalah tiket kendaraan.
次の駅で電車を（　）。|降ります|閉めます|返します|降りる berarti turun dari kendaraan.
電車を待つ場所を（　）といいます。|ホーム|レジ|台所|ホーム berarti peron.
客：新宿へ行く電車は何番線ですか。駅員：（　）|三番線です。|三枚です。|三人です。|Nomor peron memakai 番線.
客：この電車は東京駅に止まりますか。駅員：（　）|はい、止まります。|いいえ、買いません。|はい、飲みます。|Menjawab apakah kereta berhenti di stasiun itu.
客：切符をなくしてしまいました。駅員：（　）|こちらに来てください。|お先に失礼します。|ごちそうさまです。|Petugas meminta penumpang datang ke tempatnya.
restaurant|食堂|食堂の案内|入口|店員|食事|営業|注文
食べたい料理を店員に（　）。|注文します|返却します|出発します|注文する berarti memesan makanan.
食事が終わったら（　）をします。|会計|洗濯|予約変更|会計 berarti pembayaran di kasir.
温かいお茶を（　）に入れます。|コップ|財布|靴|コップ adalah gelas.
店員：何名様ですか。客：（　）|二人です。|二時です。|二階です。|Pertanyaan menanyakan jumlah orang.
店員：こちらで食べますか。客：（　）|いいえ、持ち帰りで。|はい、昨日でした。|いいえ、三番線です。|持ち帰り berarti dibawa pulang.
客：すみません、水をいただけますか。店員：（　）|はい、少々お待ちください。|お大事に。|いってらっしゃい。|Ungkapan pelayanan untuk meminta pelanggan menunggu sebentar.
office|会社|会社のお知らせ|会議室|社員|会議|開始|集合
会議の前に資料を（　）。|準備します|洗濯します|散歩します|準備する berarti mempersiapkan.
仕事の予定を手帳に（　）。|書きます|乗ります|飲みます|書く berarti menulis.
仕事が終わったら、電気を（　）。|消します|借ります|開きます|消す berarti mematikan lampu.
社員：少し遅れます。上司：（　）|わかりました。気をつけて来てください。|お誕生日おめでとう。|いただきます。|Tanggapan wajar kepada rekan yang terlambat.
社員：この書類をコピーしてもいいですか。上司：（　）|はい、どうぞ。|いいえ、雨です。|また来週でした。|Memberikan izin.
社員：お先に失礼します。同僚：（　）|お疲れさまでした。|おはようございます。|いただきます。|Ungkapan umum setelah bekerja.
recycle|ごみ集積所|ごみ出しのお知らせ|集積所|係員|資源ごみ|回収|持参
ペットボトルと紙を種類ごとに（　）。|分けます|混ぜます|食べます|分ける berarti memilah.
飲み終わったボトルを（　）から出します。|洗って|寝て|走って|洗って berarti setelah mencuci, sesuai konteks botol.
決められた日にごみを（　）。|出します|着ます|読みます|ごみを出す berarti mengeluarkan sampah untuk dikumpulkan.
住民：このごみはどこに出せばいいですか。係員：（　）|あちらの集積所です。|三百円です。|お元気ですか。|Menunjukkan lokasi pembuangan.
住民：今日、びんを出してもいいですか。係員：（　）|いいえ、明日出してください。|はい、召し上がれ。|お会計です。|Menjawab tentang waktu pembuangan.
住民：この袋で大丈夫ですか。係員：（　）|はい、その袋でいいです。|いいえ、電車です。|どういたしましてか。|Menegaskan jenis kantong yang boleh digunakan.
clinic|病院|診察の案内|受付|受付の人|診察|開始|受付
病院に行く前に電話で（　）しました。|予約|洗濯|買い物|予約 berarti membuat janji.
熱があるので医者に（　）もらいます。|診て|売って|送って|診る berarti memeriksa pasien.
薬は食事の後に（　）。|飲みます|着ます|乗ります|薬を飲む berarti minum obat.
医者：どうしましたか。患者：（　）|昨日から頭が痛いです。|駅から五分です。|これを買います。|Menjelaskan keluhan yang dialami.
受付：保険証をお持ちですか。患者：（　）|はい、これです。|はい、明日は雨です。|いいえ、四時です。|Menunjukkan dokumen yang ditanyakan.
医者：今日はゆっくり休んでください。患者：（　）|はい、わかりました。|いらっしゃいませ。|お先にどうぞか。|Menanggapi saran dokter dengan sopan.
library|図書館|図書館のお知らせ|受付|職員|本|貸出|返却
図書館で本を（　）。|借ります|払います|着ます|借りる berarti meminjam.
借りた本を図書館に（　）。|返します|捨てます|切ります|返す berarti mengembalikan.
図書館では（　）で話してください。|小さい声|大きい荷物|長い道|小さい声 berarti suara pelan.
利用者：この本はいつまで借りられますか。職員：（　）|来週の金曜日までです。|金曜日は晴れです。|駅の前です。|Menjawab batas waktu pinjam.
利用者：本を探しているんですが。職員：（　）|本の名前を教えてください。|お金を食べてください。|いってきます。|Meminta judul buku agar bisa membantu.
利用者：ここで勉強してもいいですか。職員：（　）|はい、どうぞ。|お大事に。|二百円でしたか。|Memberikan izin belajar.
workshop|工場|作業のお知らせ|作業場|担当者|作業|開始|集合
図面を見ながら木の部品を（　）。|組み立てます|飲みます|借ります|組み立てる berarti merakit.
作業の前に道具を（　）します。|確認|予約|返却|確認する berarti memeriksa atau memastikan.
使った道具を元の場所に（　）。|戻します|食べます|起きます|戻す berarti mengembalikan ke tempat semula.
新人：この道具はどう使いますか。先輩：（　）|使い方を説明しますね。|お帰りなさい。|来月生まれます。|Menawarkan penjelasan cara penggunaan.
先輩：作業が終わりましたか。新人：（　）|はい、終わりました。|はい、駅があります。|いいえ、暑い町です。|Menjawab apakah pekerjaan selesai.
新人：すみません、もう一度お願いします。先輩：（　）|はい、もう一度説明します。|いいえ、お茶です。|お誕生日です。|Menanggapi permintaan pengulangan penjelasan.
market|スーパー|スーパーの案内|入口|店員|野菜|販売|購入
野菜の（　）を見てから買います。|値段|住所|天気|値段 berarti harga.
買った野菜を家で（　）。|洗います|乗ります|書きます|洗う berarti mencuci.
このりんごは一個百円です。三個で（　）です。|三百円|百円|千円|100 yen dikali tiga adalah 300 yen.
客：この野菜はいくらですか。店員：（　）|一袋二百円です。|二百人です。|二番線です。|Menjawab harga barang.
客：もう少し小さいものはありますか。店員：（　）|はい、こちらはいかがですか。|はい、雨が降りました。|いいえ、休みました。|Menawarkan barang lain yang sesuai.
店員：ポイントカードはお持ちですか。客：（　）|いいえ、持っていません。|はい、行きません。|はい、遅くなりました。|Menjawab apakah memiliki kartu poin.
cityhall|市役所|市役所からのお知らせ|窓口|職員|手続き|受付|申請
住所が変わったら、市役所で（　）をします。|手続き|散歩|食事|手続き berarti prosedur administrasi.
名前をこの用紙に（　）。|書きます|飲みます|洗います|書く berarti menulis.
書類を受付の人に（　）。|渡します|降ります|眠ります|渡す berarti menyerahkan.
住民：住所を変更したいんですが。職員：（　）|こちらの用紙に記入してください。|ごちそうさまでした。|駅で降りてください。|Mengisi formulir untuk perubahan alamat.
住民：窓口は何時までですか。職員：（　）|午後五時までです。|五人までです。|五枚までです。|Pertanyaan menanyakan waktu tutup.
住民：どこに名前を書きますか。職員：（　）|この欄にお願いします。|その駅で降ります。|昨日の夜です。|Menunjukkan kolom formulir.
bus|バス停|バスの案内|バス停|運転手|バス|出発|乗車
バスが来るまでバス停で（　）。|待ちます|泳ぎます|食べます|待つ berarti menunggu.
降りる前にボタンを（　）。|押します|読みます|切ります|押す berarti menekan.
バスの時間を（　）で調べます。|時刻表|財布|薬局|時刻表 berarti jadwal kendaraan.
客：このバスは市役所に行きますか。運転手：（　）|はい、行きます。|はい、食べます。|いいえ、書きません。|Menjawab tujuan bus.
客：次のバスは何時ですか。係員：（　）|十時半です。|十人です。|十階です。|Menjawab jam keberangkatan.
客：ここで降りてもいいですか。運転手：（　）|次の停留所でお願いします。|いただきます。|お誕生日おめでとう。|Menjelaskan tempat turun yang tepat.
laundry|コインランドリー|洗濯の案内|洗濯機の前|係員|洗濯|利用開始|利用
汚れた服を洗濯機に（　）。|入れます|売ります|読みます|入れる berarti memasukkan.
洗った服を乾燥機で（　）。|乾かします|借ります|開けます|乾かす berarti mengeringkan.
洗濯機にお金を入れて、ボタンを（　）。|押します|着ます|飲みます|押す berarti menekan.
客：この洗濯機は空いていますか。係員：（　）|はい、使えますよ。|はい、食べられます。|いいえ、昨日です。|Menjelaskan mesin tersedia.
客：使い方がわからないんですが。係員：（　）|ご説明しますね。|お大事に。|おかえりなさい。|Menawarkan penjelasan.
客：洗濯はあと何分かかりますか。係員：（　）|あと十分です。|あと十円です。|あと十人です。|Menjawab durasi tersisa.
restaurant|喫茶店|喫茶店のお知らせ|カウンター|店員|飲み物|営業|注文
コーヒーに砂糖を（　）。|入れます|降ります|書きます|入れる berarti memasukkan.
温かい飲み物を注文する前に（　）を見ます。|メニュー|時刻表|保険証|メニュー adalah daftar makanan dan minuman.
店で友達と（　）をします。|おしゃべり|洗濯|手続き|おしゃべり berarti mengobrol.
客：アイスコーヒーを一つお願いします。店員：（　）|かしこまりました。|お大事に。|お先に失礼します。|Ungkapan sopan untuk menerima pesanan.
店員：砂糖はお入れしますか。客：（　）|いいえ、いりません。|はい、電車です。|昨日でした。|Menolak tambahan gula dengan sopan.
客：ここに座ってもいいですか。店員：（　）|はい、どうぞ。|二百円の駅です。|ごちそうさまでしたか。|Memberikan izin duduk.
office|研修会|研修会のお知らせ|研修室|講師|研修|開始|参加
説明を聞きながらメモを（　）。|取ります|乗ります|閉めます|メモを取る berarti mencatat.
わからないことを先生に（　）。|質問します|洗濯します|出発します|質問する berarti bertanya.
研修の後、アンケートに（　）します。|回答|乗車|返却|回答する berarti memberikan jawaban.
参加者：もう少しゆっくり話してください。講師：（　）|はい、わかりました。|おいしいですね。|帰ってきました。|Menyetujui permintaan bicara lebih pelan.
講師：何か質問はありますか。参加者：（　）|はい、一つあります。|はい、二時です。|お会計です。|Menjawab bahwa ada satu pertanyaan.
参加者：資料をもらってもいいですか。講師：（　）|はい、どうぞ。|お大事に。|雨が降りますか。|Memberikan izin mengambil materi.
cityhall|地域センター|地域センターの案内|受付|係員|交流会|開始|参加
地域のイベントに（　）します。|参加|洗濯|会計|参加する berarti ikut berpartisipasi.
イベントの場所を地図で（　）。|調べます|洗います|飲みます|調べる berarti mencari informasi.
初めて会った人に（　）します。|あいさつ|出発|洗濯|あいさつ berarti memberi salam.
参加者：初めて来ました。係員：（　）|ようこそ。こちらへどうぞ。|お先に失礼します。|薬を飲みます。|Menyambut peserta baru.
参加者：参加費はいくらですか。係員：（　）|無料です。|五時です。|駅の前です。|無料 berarti gratis.
参加者：友達も連れてきていいですか。係員：（　）|はい、もちろんです。|いってらっしゃい。|お大事に。|Memberikan izin membawa teman."""
lines = raw.splitlines()
scenes = []
for i in range(0, len(lines), 7):
    head = lines[i].split("|")
    assert len(head) == 8, (i, head)
    scene = dict(
        zip(
            ["art", "place", "title", "where", "staff", "event", "action", "verb"], head
        )
    )
    scene["moji"] = [x.split("|") for x in lines[i + 1 : i + 4]]
    scene["kaiwa"] = [x.split("|") for x in lines[i + 4 : i + 7]]
    assert all(len(x) == 5 for x in scene["moji"] + scene["kaiwa"])
    scenes.append(scene)
assert len(scenes) == 15
names = ["田中", "佐藤", "鈴木", "高橋", "伊藤", "山本", "中村"]
days = ["月曜日", "火曜日", "水曜日", "木曜日", "金曜日", "土曜日", "日曜日"]
times = [
    "午前九時",
    "午前十時",
    "午前十一時",
    "午後一時",
    "午後二時",
    "午後三時",
    "午後四時",
]
# Listening/reading scenarios are fictitious; the text and correct answer are computed from the same facts.
# Different combinations of names, day, time and task produce 42 variations per scene.
allpacks = []
for p in range(42):
    rng = random.Random(881 + p)
    sections = [[], [], [], []]
    for j, s in enumerate(scenes):
        person = names[(p + j) % 7]
        day = days[(p // 7 + j) % 7]
        t = (p + j * 2) % 7
        t2 = (t + 1 + p // 7) % 7
        if t2 == t:
            t2 = (t + 1) % 7
        loc = s["where"]
        place = s["place"]
        event = s["event"]
        action = s["action"]
        art = s["art"]
        title = s["title"]
        variant = (p + j) % 3
        for si, key in enumerate(["moji", "kaiwa"]):
            stem, answer, b, c, why = s[key][variant]
            context = (
                f"{person}さんは{day}に{place}に行きました。"
                if si == 0
                else f"{day}、{place}での会話（{person}さん）。"
            )
            # This context is intentionally visible, not a claim of a different underlying skill.
            sections[si].append(
                dict(
                    art=art,
                    prompt=(
                        "絵と文を見て、正しい言葉を選んでください。"
                        if si == 0
                        else "会話を読んで、正しい答えを選んでください。"
                    ),
                    text=context + "\n" + stem,
                    answer=answer,
                    options=[answer, b, c],
                    why=why,
                )
            )
        old = times[t]
        new = times[t2]
        alt = times[(t2 + 2) % 7]
        if alt == old:
            alt = times[(t2 + 3) % 7]
        sections[2].append(
            dict(
                art=art,
                prompt="音声を聞いて、質問に答えてください。",
                **listening(p, j),
            )
        )
        d2 = days[(p // 7 + j + 1) % 7]
        d3 = days[(p // 7 + j + 3) % 7]
        # Fictitious notice, including location-specific context; three comprehension modes.
        notice = f"{title}\n{person}さんへ\n{day}は{old}から{new}まで、{place}の{loc}でご案内します。\n当日は受付で名前を伝えてください。\n{d2}はお休みです。"
        mode = (p + 2 * j) % 3
        if mode == 0:
            q = "何曜日がお休みですか。"
            ans = d2
            opts = [ans, day, d3]
            why = f"Pengumuman menyebut {d2} tutup."
        elif mode == 1:
            q = "受付で何を伝えますか。"
            ans = "名前"
            opts = [ans, "住所", "電話番号"]
            why = "Di bagian penerimaan, sebutkan nama (名前)."
        else:
            q = "どこで案内がありますか。"
            ans = loc
            opts = [ans, "公園", "空港"]
            why = f"Lokasi tertulis adalah {place}・{loc}."
        sections[3].append(
            dict(
                art=art,
                prompt="お知らせを読んで、質問に答えてください。",
                text=q,
                passage=notice,
                answer=ans,
                options=opts,
                why=why,
            )
        )
        for si in range(4):
            sections[si][-1]["scene"] = j
            # Vocabulary panels show the specific action for each variant.
            vocabulary_art = [
                (0, 4, 5),
                (4, 5, 0),
                (4, 5, 0),
                (0, 4, 5),
                (0, 4, 5),
                (4, 0, 5),
                (0, 4, 5),
                (0, 4, 5),
                (5, 4, 0),
                (0, 4, 5),
                (0, 4, 5),
                (0, 4, 5),
                (4, 0, 5),
                (4, 0, 5),
                (0, 4, 5),
            ]
            panel = vocabulary_art[j][variant] if si == 0 else si
            # Adjacent packages use disjoint art sets. For the 3 extra
            # contexts, use a cafe still life, study desk, and festival.
            if p % 2 == 1 and si in (1, 3):
                panel = {1: 6, 3: 7}[si]
            name = f"scenes/{panel}-{j:02}"
            if p % 2 == 1 and si == 2:
                name = (
                    art
                    if j < 12
                    else ["scenes/6-15", "scenes/2-15", "scenes/7-15"][j - 12]
                )
            sections[si][-1]["art"] = name
    # Ensure times in the notice are in chronological order, even across wraparound.
    for q in sections[3]:
        # for generated schedules, sort displayed start/end, since answer doesn't depend on time
        m = re.search(
            r"(午前[九十]+時|午後[一二三四]時)から(午前[九十]+時|午後[一二三四]時)まで",
            q["passage"],
        )
        if m and times.index(m[1]) > times.index(m[2]):
            q["passage"] = q["passage"].replace(m[0], f"{m[2]}から{m[1]}まで")
    for si, items in enumerate(sections):
        rng.shuffle(items)
        for k, q in enumerate(items):
            rng.shuffle(q["options"])
            q["id"] = f"{p+1:02d}-{si}-{k+1:02d}"
            q["section"] = si
            assert len(set(q["options"])) == 3 and q["answer"] in q["options"]
    allpacks.append({"id": p + 1, "questions": [q for sec in sections for q in sec]})
(ROOT / "bank.json").write_text(
    json.dumps(allpacks, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
)
print(len(allpacks), sum(len(p["questions"]) for p in allpacks))
