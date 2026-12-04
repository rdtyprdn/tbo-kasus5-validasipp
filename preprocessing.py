import re

def preprocess_and_tokenize(text: str) -> list[str]:
    """
    Membersihkan teks input kalimat Bahasa Bali dan memecahnya menjadi token.
    Aturan eksplisit:
    1. Mengubah semua huruf menjadi huruf kecil (lowercase).
    2. Menghapus spasi berlebih di awal, akhir, maupun di tengah kalimat.
    3. Menghapus tanda baca (. , ? ! " ') kecuali tanda hubung (-) untuk kata ulang.
    4. Memecah kalimat menjadi daftar kata (token) berdasarkan spasi.
    """
    if not text or not isinstance(text, str):
        return []

    # 1. Ubah ke huruf kecil dan hapus spasi di ujung kiri/kanan
    cleaned = text.lower().strip()

    # 2. Hapus tanda baca (pertahankan huruf, angka, spasi, dan tanda hubung '-')
    cleaned = re.sub(r'[^\w\s-]', '', cleaned)

    # 3. Pecah menjadi daftar kata (otomatis menghapus spasi ganda)
    tokens = cleaned.split()
    return tokens


# Bagian ini hanya untuk mengetes file ini secara mandiri
if __name__ == "__main__":
    contoh_1 = "  I Meme di paon.  "
    contoh_2 = "Cerik-cerike   di   jaba   ibi sanja!"
    
    print("Input 1 :", contoh_1)
    print("Output 1:", preprocess_and_tokenize(contoh_1))
    print("-" * 40)
    print("Input 2 :", contoh_2)
    print("Output 2:", preprocess_and_tokenize(contoh_2))