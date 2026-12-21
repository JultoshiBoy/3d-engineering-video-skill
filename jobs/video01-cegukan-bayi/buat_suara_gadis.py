# buat_suara_gadis.py - bikin narasi "Kenapa bayi bisa cegukan?" dengan suara id-ID-GadisNeural (Edge TTS, gratis)
# Cara pakai (butuh Python 3.9+ dan internet):
#   pip install edge-tts
#   python buat_suara_gadis.py
# Hasilnya 4 file di folder yang sama: gadis_r0.mp3, gadis_r0_words.json, gadis_r10.mp3, gadis_r10_words.json
# Kirim keempat file itu ke Claude. (r0 = kecepatan normal, r10 = sepuluh persen lebih cepat)
import asyncio, json
import edge_tts

TEXT = 'Pernah lihat bayi cegukan berkali-kali, sampai badannya ikut tersentak? Penyebabnya ada di otot berbentuk kubah di bawah paru-paru, namanya diafragma. Normalnya, diafragma turun dengan tenang, dan udara mengalir masuk dengan mulus. Saat cegukan, diafragma tiba-tiba tersentak ke bawah. Udara tersedot masuk dengan cepat, lalu pita suara menutup rapat dalam sepersekian detik. Aliran udara terhenti mendadak, dan keluarlah bunyi hik. Lalu kenapa bayi sering sekali cegukan? Saat menyusu, lambungnya cepat penuh oleh susu, ditambah udara yang ikut tertelan. Lambung yang menggembung menekan diafragma dari bawah, dan memicu sentakan tadi. Cegukan bahkan sudah terlihat sejak di dalam rahim, mulai sekitar usia kehamilan sembilan minggu. Peneliti menduga, setiap cegukan membantu otak bayi belajar mengenali otot napasnya sendiri. Jadi kalau bayi cegukan, sendawakan dia, beri jeda saat menyusu, lalu tunggu saja. Menempelkan benang basah di dahi? Itu cuma mitos. Tapi kalau cegukannya tak kunjung berhenti, atau bayi sampai muntah dan rewel, periksakan ke dokter. Selebihnya, hik kecil itu bukan masalah, cuma diafragma mungil yang sedang kaget.'
VOICE = "id-ID-GadisNeural"

async def take(rate, name):
    words = []
    com = edge_tts.Communicate(TEXT, VOICE, rate=rate, boundary="WordBoundary")
    with open(name + ".mp3", "wb") as f:
        async for chunk in com.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                words.append({"t0": chunk["offset"] / 1e7, "dur": chunk["duration"] / 1e7, "text": chunk["text"]})
    json.dump({"voice": VOICE, "rate": rate, "words": words}, open(name + "_words.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print(name, len(words), "kata, selesai di", round(words[-1]["t0"] + words[-1]["dur"], 1), "detik")

asyncio.run(take("+0%", "gadis_r0"))
asyncio.run(take("+10%", "gadis_r10"))
print("Beres. Kirim 4 file gadis_* ke Claude.")
