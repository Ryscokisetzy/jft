"""Short announcements, phone messages and instructions for 15 everyday contexts."""

# Each line contains a narrative, a contextual question, four plausible alternatives,
# and the Indonesian glosses. Day, time, and specific details change by package.
rows = """{day}にコンビニで荷物を受け取ります。{time}に行くつもりです。受け取りには、{item}が必要です。|荷物を受け取るとき、何が必要ですか。|学生証/運転免許証/パスポート/予約番号|kartu pelajar/SIM/paspor/nomor reservasi
{day}の電車についてお知らせします。{time}に出発する東京行きは、{item}から出ます。足元にご注意ください。|東京行きは何番線から出ますか。|一番線/二番線/三番線/五番線|jalur 1/jalur 2/jalur 3/jalur 5
もしもし、食堂の田中です。{day}のご予約ですね。お時間は{time}、人数は{item}で承りました。|何人で予約しましたか。|二人/三人/四人/五人|dua orang/tiga orang/empat orang/lima orang
次の会議は{day}です。いつもの部屋は使えません。{time}に、{item}に集まってください。|みんなはどこに集まりますか。|社長室/食堂/ロビー/第二会議室|ruang direktur/kantin/lobi/ruang rapat kedua
ごみの出し方が変わります。{item}は、毎週{day}に集めます。その日の{time}までに出してくださいね。|何を集めますか。|古い新聞/空き缶/ペットボトル/古い服|koran bekas/kaleng kosong/botol plastik/pakaian bekas
こちらはさくら病院です。次の診察は、{day}の{time}です。受付で、{item}を見せてください。|受付で何を見せますか。|診察券/保険証/予約のメール/紹介状|kartu pasien/kartu asuransi/email reservasi/surat rujukan
図書館からのお知らせです。{day}は、{time}から、{item}があります。参加したい方は、受付にお越しください。|図書館では何がありますか。|読書会/日本語の教室/映画の上映会/絵本の読み聞かせ|klub membaca/kelas bahasa Jepang/pemutaran film/pembacaan buku cerita
工場で働く皆さん、{day}は{time}から作業を始めます。始める前に、{item}を確認してください。|作業の前に何を確認しますか。|道具の数/機械のスイッチ/材料の名前/今日の予定|jumlah alat/sakelar mesin/nama bahan/jadwal hari ini
いらっしゃいませ。今週の{day}は、特別セールです。{time}から、{item}が半額になります。ぜひお越しください。|何が半額になりますか。|りんご/トマト/卵/牛乳|apel/tomat/telur/susu
市役所からのお知らせです。{day}の{time}から、外国の方のための相談会があります。会場は、{item}です。|相談会はどこですか。|一階のロビー/二階の会議室/三階のホール/別館の受付|lobi lantai satu/ruang rapat lantai dua/aula lantai tiga/resepsionis gedung sebelah
駅前からバスに乗るんだね。{day}なら、{time}に出るバスが便利だよ。{item}で降りたら、すぐそこだよ。|どこでバスを降りますか。|市役所前/公園前/病院前/大学前|depan balai kota/depan taman/depan rumah sakit/depan universitas
いつもご利用ありがとうございます。{day}の{time}から、点検のため、{item}が使えません。ほかの機械をご利用ください。|何が使えなくなりますか。|大型の洗濯機/小型の洗濯機/乾燥機/両替機|mesin cuci besar/mesin cuci kecil/mesin pengering/mesin penukar uang
駅の近くに新しい喫茶店ができたよ。{day}の{time}に行かない？ ここのおすすめは、{item}だって。|店のおすすめは何ですか。|チーズケーキ/アイスコーヒー/紅茶/卵サンド|kue keju/es kopi/teh hitam/roti lapis telur
研修に参加する皆さんに連絡します。今度の{day}、{time}から研修を始めます。必ず、{item}を持ってきてください。|何を持っていきますか。|ノートパソコン/辞書/名刺/赤いペン|laptop/kamus/kartu nama/pena merah
皆さん、こんにちは。地域センターでは、{day}の{time}から、{item}を開きます。お友達も誘ってくださいね。|どんなイベントがありますか。|料理教室/ダンス教室/音楽会/写真展|kelas memasak/kelas menari/konser musik/pameran foto""".splitlines()
days = "月曜日 火曜日 水曜日 木曜日 金曜日 土曜日 日曜日".split()
hours = "午前九時 午前十時 午前十一時 午後一時 午後二時 午後三時 午後四時".split()
verbs = "荷物を受け取りに行きますか 電車が出発しますか 予約していますか 集まりますか ごみを出しますか 診察がありますか イベントがありますか 作業を始めますか セールが始まりますか 相談会が始まりますか バスが出ますか 点検が始まりますか 喫茶店に行きますか 研修が始まりますか イベントが始まりますか".split()


def listening(p, j):
    story, question, opts, gloss = rows[j].split("|")
    # 42 different (weekday, hour) pairs per setting; keep business hours realistic.
    pool = (
        hours
        if j not in (2, 4, 5, 9)
        else {
            2: "午前十一時 午後一時 午後二時 午後五時 午後六時 午後七時".split(),
            4: "午前六時 午前六時半 午前七時 午前七時半 午前八時 午前八時半".split(),
            5: "午前九時 午前十時 午前十一時 午後二時 午後三時 午後四時".split(),
            9: hours[:6],
        }[j]
    )
    daylist = days if j not in (3, 5, 9, 13) else days[:5]
    choices = opts.split("/")
    d = (p + j * 3) % len(daylist)
    h = (p // len(daylist) + d * 2 + j * 3) % len(pool)
    k = (p * 3 + j + p // 7) % 4
    day, tm, item = daylist[d], pool[h], choices[k]
    story = story.format(day=day, time=tm, item=item)
    mode = (p + j) % 3
    if mode == 0:
        answer = item
        why = "Kata kuncinya " + answer + " (" + gloss.split("/")[k] + ")."
    elif mode == 1:
        choices = daylist
        answer = day
        question = "何曜日に" + verbs[j] + "。"
        why = (
            "Hari yang disebut adalah "
            + answer
            + " ("
            + ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"][d]
            + ")."
        )
    else:
        choices = pool
        answer = tm
        question = ("何時までに" if j == 4 else "何時に") + verbs[j] + "。"
        why = (
            "Waktu yang diminta adalah "
            + tm
            + ". 午前 berarti sebelum tengah hari dan 午後 berarti sesudah tengah hari."
        )
    i = choices.index(answer)
    options = [answer, choices[(i + 1) % len(choices)], choices[(i - 1) % len(choices)]]
    return dict(text=question, audio=story, options=options, answer=answer, why=why)
