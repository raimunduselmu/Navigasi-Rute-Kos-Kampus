"""
=====================================================================
 SISTEM NAVIGASI BERANGKAT KULIAH MAHASISWA (UNS) - VISUAL & COMPASS
=====================================================================
Pembaruan Struktur Algoritma & Visualisasi:
1. Pembalikan Sumbu Koordinat: Kos di UTARA (Atas / Y Positif), 
   Fakultas di SELATAN (Bawah / Y Negatif).
2. Cross-Edges (Jalur Pintas): Ditambahkan jalur alternatif antar-kos 
   dan antar-fakultas agar navigasi di lapangan lebih realistis.
3. Fitur Legenda Terperinci & Kompas: Membantu navigasi visual di peta.
4. Tanpa Perubahan Fitur: Mempertahankan 3 menu utama asli tanpa penambahan.

Kebutuhan Library:
pip install networkx matplotlib
=====================================================================
"""

import heapq
import math
from itertools import permutations
from dataclasses import dataclass

try:
    import networkx as nx
    import matplotlib.pyplot as plt
    VISUALISASI_TERSEDIA = True
except ImportError:
    VISUALISASI_TERSEDIA = False
    print("WARNING: Modul 'networkx' atau 'matplotlib' tidak ditemukan.")
    print("Visualisasi peta dinonaktifkan. Install dengan: pip install networkx matplotlib\n")


KECEPATAN_JALAN = 80  # meter per menit, asumsi kecepatan jalan kaki mahasiswa


# =====================================================================
# STRUKTUR DATA
# =====================================================================

@dataclass
class Fakultas:
    nama: str
    jam_kuliah_pertama: str = "-"


@dataclass
class Kos:
    nama: str
    harga: int
    fasilitas: str


@dataclass
class Edge:
    asal: str
    tujuan: str
    jalan: str
    jarak: int
    instruksi: str


@dataclass
class HasilRute:
    rute: list
    total_jarak: int


@dataclass
class HasilSurvei:
    urutan_fakultas: list
    segmen_rute: list
    total_jarak: int


# =====================================================================
# DISJOINT SET (UNION-FIND) UNTUK VALIDASI KONEKTIVITAS
# =====================================================================

class DisjointSet:
    def __init__(self):
        self.parent = {}

    def make_set(self, node):
        self.parent[node] = node

    def find(self, node):
        if self.parent[node] != node:
            self.parent[node] = self.find(self.parent[node])
        return self.parent[node]

    def union(self, a, b):
        root_a, root_b = self.find(a), self.find(b)
        if root_a != root_b:
            self.parent[root_b] = root_a


# =====================================================================
# DATA UTAMA (GRAPH & KOORDINAT)
# =====================================================================

daftar_node = []
koordinat_node = {}            # nama_node -> (x, y) untuk peta & mata angin
daftar_fakultas = []
jarak_fakultas_ke_gerbel = {}
daftar_kos = []
daftar_jalan = []
graph = {}


def hitung_arah_mata_angin(x1, y1, x2, y2):
    """Menghitung arah mata angin dari titik asal ke tujuan"""
    dx = x2 - x1
    dy = y2 - y1
    angle = math.degrees(math.atan2(dy, dx))
    
    if angle < 0:
        angle += 360

    if 22.5 <= angle < 67.5: return "Timur Laut"
    elif 67.5 <= angle < 112.5: return "Utara"
    elif 112.5 <= angle < 157.5: return "Barat Laut"
    elif 157.5 <= angle < 202.5: return "Barat"
    elif 202.5 <= angle < 247.5: return "Barat Daya"
    elif 247.5 <= angle < 292.5: return "Selatan"
    elif 292.5 <= angle < 337.5: return "Tenggara"
    else: return "Timur"


def buat_instruksi(asal, tujuan, jalan, jarak):
    """Membuat instruksi bahasa natural berbasis arah mata angin yang sopan dan jelas"""
    x1, y1 = koordinat_node[asal]
    x2, y2 = koordinat_node[tujuan]
    arah = hitung_arah_mata_angin(x1, y1, x2, y2)
    
    if tujuan in daftar_fakultas:
        return f"Dari {asal}, berjalanlah ke arah {arah} menyusuri {jalan} sejauh {jarak} meter hingga Anda tiba di fakultas tujuan ({tujuan})."
    elif any(kos.nama == tujuan for kos in daftar_kos):
        return f"Dari {asal}, arahkan langkah ke {arah} melewati {jalan} sejauh {jarak} meter untuk menuju ke {tujuan}."
    else:
        return f"Dari {asal}, teruskan perjalanan ke arah {arah} melalui {jalan} sejauh {jarak} meter menuju titik patokan {tujuan}."


def tambah_node(node, x, y):
    if node not in daftar_node:
        daftar_node.append(node)
        graph[node] = []
        koordinat_node[node] = (x, y)


def tambah_fakultas(nama, jarak_ke_gerbel, x, y, jam="-"):
    daftar_fakultas.append(nama)
    jarak_fakultas_ke_gerbel[nama] = jarak_ke_gerbel
    tambah_node(nama, x, y)

    tambah_jalur_dua_arah(nama, "Gerbel", "Akses Fakultas-Gerbel", jarak_ke_gerbel)


def tambah_kos(nama, harga, fasilitas, x, y):
    daftar_kos.append(Kos(nama, harga, fasilitas))
    tambah_node(nama, x, y)


def tambah_jalur_dua_arah(asal, tujuan, jalan, jarak):
    instruksi_pergi = buat_instruksi(asal, tujuan, jalan, jarak)
    instruksi_balik = buat_instruksi(tujuan, asal, jalan, jarak)

    edge_pergi = Edge(asal, tujuan, jalan, jarak, instruksi_pergi)
    edge_balik = Edge(tujuan, asal, jalan, jarak, instruksi_balik)

    daftar_jalan.append(edge_pergi)

    graph[asal].append(edge_pergi)
    graph[tujuan].append(edge_balik)


def isi_data():
    # Menambahkan node beserta posisi koordinat kartesius (X, Y)
    # Gerbel diposisikan sebagai jangkar pusat di (0,0)
    tambah_node("Gerbel", 0, 0)

    # ==========================================
    # AREA FAKULTAS (SISI SELATAN / Y NEGATIF)
    # ==========================================
    tambah_fakultas("FK", 40, 0, -40, "07:00")
    tambah_fakultas("FMIPA", 200, 100, -173, "07:00")
    tambah_fakultas("FKIP", 300, -150, -250, "07:30")
    tambah_fakultas("FISIP", 700, -300, -630, "08:00")
    tambah_fakultas("FEB", 800, 300, -740, "07:00")
    tambah_fakultas("FT", 900, -500, -750, "08:00")
    tambah_fakultas("FP", 1100, 500, -980, "07:30")

    # ==========================================
    # AREA PATOKAN (SISI UTARA / Y POSITIF)
    # ==========================================
    tambah_node("Toko Vape", -100, 111)
    tambah_node("Pertigaan ISI", -250, 111)
    tambah_node("Titik Lurus 40 Meter", 0, 40)

    # ==========================================
    # AREA KOS (SISI UTARA / Y POSITIF)
    # ==========================================
    tambah_kos("Kos Sora", 850000, "WiFi, KM Dalam", -110, 111)
    tambah_kos("Kos Azzahra", 700000, "WiFi, KM Luar", -250, 211)
    tambah_kos("Kos Bata Merah", 1000000, "WiFi, KM Dalam", -250, 11)
    tambah_kos("Kos Sakura", 950000, "WiFi, KM Dalam", 200, 40)
    tambah_kos("Kos Win", 750000, "WiFi, Sepeda", 0, 320)

    # ==========================================
    # KONEKTIVITAS RUTE UTAMA
    # ==========================================
    tambah_jalur_dua_arah("Gerbel", "Toko Vape", "Jalan Dewa", 150)
    tambah_jalur_dua_arah("Toko Vape", "Kos Sora", "Gang Sora", 10)
    tambah_jalur_dua_arah("Toko Vape", "Pertigaan ISI", "Jalan Dewa", 150)
    tambah_jalur_dua_arah("Pertigaan ISI", "Kos Azzahra", "Jalur Azzahra", 100)
    tambah_jalur_dua_arah("Pertigaan ISI", "Kos Bata Merah", "Jalur Bata Merah", 100)
    tambah_jalur_dua_arah("Gerbel", "Titik Lurus 40 Meter", "Jalan Lurus Utama", 40)
    tambah_jalur_dua_arah("Titik Lurus 40 Meter", "Kos Sakura", "Jalur Sakura", 200)
    tambah_jalur_dua_arah("Titik Lurus 40 Meter", "Kos Win", "Jalur Win", 280)

    # ==========================================
    # JALUR BARU / PINTASAN (CROSS-EDGES)
    # ==========================================
    # 1. Jalur Pintas Antar-Kos (Utara)
    tambah_jalur_dua_arah("Kos Bata Merah", "Kos Sora", "Gang Pintas Bata-Sora", 120)
    tambah_jalur_dua_arah("Kos Sakura", "Kos Win", "Gang Alternatif Sakura-Win", 180)

    # 2. Jalur Pintas Antar-Fakultas (Selatan)
    tambah_jalur_dua_arah("FT", "FISIP", "Jalan Lintas Teknik-Sosial", 300)
    tambah_jalur_dua_arah("FISIP", "FKIP", "Jalan Tembus FISIP-FKIP", 350)
    tambah_jalur_dua_arah("FMIPA", "FEB", "Jalan Penghubung MIPA-FEB", 250)
    tambah_jalur_dua_arah("FEB", "FP", "Jalan Tembus FEB-Pertanian", 310)


# =====================================================================
# VISUALISASI MAP (PETA INTERAKTIF)
# =====================================================================

def tampilkan_peta(rute=None):
    if not VISUALISASI_TERSEDIA:
        print("\n[!] Tidak dapat menampilkan peta. Install matplotlib & networkx.")
        return

    G = nx.Graph()
    for asal, edges in graph.items():
        for edge in edges:
            G.add_edge(asal, edge.tujuan, weight=edge.jarak)

    # Memisahkan jenis node untuk memberi warna berbeda (legenda)
    nodes_fakultas = [n for n in G.nodes if n in daftar_fakultas]
    nodes_kos = [n for n in G.nodes if any(kos.nama == n for kos in daftar_kos)]
    nodes_patokan = [n for n in G.nodes if n not in nodes_fakultas and n not in nodes_kos]

    plt.figure(figsize=(11, 9))
    
    # Menggambar node dengan warna spesifik dan menyematkannya di legenda
    nx.draw_networkx_nodes(G, koordinat_node, nodelist=nodes_fakultas, node_color='#4CAF50', label='Gedung Fakultas', node_size=500, edgecolors='black')
    nx.draw_networkx_nodes(G, koordinat_node, nodelist=nodes_kos, node_color='#2196F3', label='Area Hunian Kos', node_size=500, edgecolors='black')
    nx.draw_networkx_nodes(G, koordinat_node, nodelist=nodes_patokan, node_color='#FFC107', label='Titik Patokan Jalan', node_size=300, edgecolors='black')

    # Menggambar Edge (Jalan Penghubung)
    nx.draw_networkx_edges(G, koordinat_node, edge_color='#BDBDBD', style='dashed', width=1.5)

    # Jika ada rute aktif, gambarkan secara tebal berwarna merah menyala
    if rute:
        rute_edges = [(rute[i], rute[i + 1]) for i in range(len(rute) - 1)]
        nx.draw_networkx_edges(G, koordinat_node, edgelist=rute_edges, edge_color='#F44336', width=3.5, label='Rute Tercepat Anda')

    # Label Teks
    nx.draw_networkx_labels(G, koordinat_node, font_size=8, font_weight='bold', font_color='black')

    plt.title("PETA NAVIGASI MAHASISWA UNS\n[ Layout: Kos di Utara (Atas) | Fakultas di Selatan (Bawah) ]", fontsize=13, fontweight='bold', pad=15)
    plt.legend(scatterpoints=1, loc='upper right', framealpha=0.9, facecolor='white', edgecolor='gray')
    
    # Kompas Visual sesuai orientasi baru peta
    plt.text(0.06, 0.12, '     U (Utara)\n         |\nB <----+----> T\n         |\n     S (Selatan)', 
             transform=plt.gca().transAxes, fontsize=10, fontweight='bold', 
             ha='center', va='center', bbox=dict(boxstyle='round,pad=0.5', facecolor='#F5F5F5', alpha=0.9, edgecolor='gray'))

    plt.axis('off')
    print("\nMembuka jendela visualisasi peta... Tutup jendela grafik tersebut untuk kembali ke menu CLI.")
    plt.show()


# =====================================================================
# HELPER & DIJKSTRA
# =====================================================================

def baca_angka(prompt, mini, maks):
    while True:
        teks = input(prompt).strip()
        try:
            angka = int(teks)
            if mini <= angka <= maks:
                return angka
        except ValueError:
            pass
        print(f"Masukan tidak valid! Harus angka antara {mini} sampai {maks}.")


def estimasi_waktu_menit(jarak):
    return -(-jarak // KECEPATAN_JALAN)


def dijkstra(asal, tujuan):
    jarak = {node: float("inf") for node in daftar_node}
    sebelumnya = {node: None for node in daftar_node}

    jarak[asal] = 0
    pq = [(0, asal)]

    while pq:
        jarak_sekarang, sekarang = heapq.heappop(pq)

        if jarak_sekarang > jarak[sekarang]:
            continue

        for edge in graph[sekarang]:
            tetangga = edge.tujuan
            jarak_baru = jarak[sekarang] + edge.jarak

            if jarak_baru < jarak[tetangga]:
                jarak[tetangga] = jarak_baru
                sebelumnya[tetangga] = sekarang
                heapq.heappush(pq, (jarak_baru, tetangga))

    if jarak[tujuan] == float("inf"):
        return HasilRute([], float("inf"))

    rute = []
    node = tujuan
    while node is not None:
        rute.append(node)
        node = sebelumnya[node]
    rute.reverse()

    return HasilRute(rute, jarak[tujuan])


def cari_edge(asal, tujuan):
    for edge in graph[asal]:
        if edge.tujuan == tujuan:
            return edge
    return None


def get_jarak_dari_gerbel(nama_fakultas):
    hasil = dijkstra("Gerbel", nama_fakultas)
    return hasil.total_jarak


def tampilkan_instruksi_rute(rute):
    for i in range(len(rute) - 1):
        asal, tujuan = rute[i], rute[i + 1]
        edge = cari_edge(asal, tujuan)
        if edge is not None:
            print(f" Langkah {i + 1}: {edge.instruksi} (Jarak: {edge.jarak} m)")


# =====================================================================
# VALIDASI KONEKTIVITAS GRAPH
# =====================================================================

def cek_konektivitas_graph():
    ds = DisjointSet()
    for node in daftar_node:
        ds.make_set(node)
    for edge in daftar_jalan:
        ds.union(edge.asal, edge.tujuan)

    root_awal = ds.find(daftar_node[0])
    terhubung = all(ds.find(node) == root_awal for node in daftar_node)

    if terhubung:
        print("✓ Pengecekan sistem: Semua rute jalan, kos, dan fakultas saling terhubung dengan baik.")
    else:
        print("! Pengecekan sistem: Terdapat lokasi yang terisolasi dari rute utama.")


# =====================================================================
# FITUR MENU
# =====================================================================

def pilih_titik_awal():
    pilihan_awal = ["Gerbel"] + [kos.nama for kos in daftar_kos]
    print("\n[ Pilih Titik Keberangkatan ]")
    for i, titik in enumerate(pilihan_awal, start=1):
        print(f"{i}. {titik}")
    pilihan = baca_angka("> Masukkan nomor keberangkatan: ", 1, len(pilihan_awal))
    return pilihan_awal[pilihan - 1]


def navigasi_detail():
    titik_awal = pilih_titik_awal()
    
    print("\n[ Pilih Fakultas Tujuan ]")
    for i, nama in enumerate(daftar_fakultas, start=1):
        print(f"{i}. {nama}")
    pilihan = baca_angka("> Masukkan nomor fakultas: ", 1, len(daftar_fakultas))
    fakultas_tujuan = daftar_fakultas[pilihan - 1]

    print(f"\n--- PANDUAN RUTE: {titik_awal} -> {fakultas_tujuan} ---")
    hasil = dijkstra(titik_awal, fakultas_tujuan)

    if hasil.total_jarak == float("inf"):
        print("Maaf, rute tidak ditemukan.")
        return

    print("Rute yang dilewati: " + " ➔ ".join(hasil.rute))
    print("\nInstruksi Perjalanan:")
    tampilkan_instruksi_rute(hasil.rute)

    waktu = estimasi_waktu_menit(hasil.total_jarak)
    print(f"\nTotal jarak tempuh    : {hasil.total_jarak} meter")
    print(f"Estimasi waktu jalan  : {waktu} menit")
    
    tampilkan_peta(hasil.rute)


def main():
    isi_data()
    print("=========================================================")
    cek_konektivitas_graph()
    print("=========================================================\n")

    while True:
        print("=========================================================")
        print("   SISTEM NAVIGASI BERANGKAT KULIAH MAHASISWA (UNS)")
        print("=========================================================")
        print("1. Lihat Peta Kampus Keseluruhan")
        print("2. Panduan Navigasi Detail (Kos/Gerbel -> Fakultas)")
        print("3. Keluar")
        print("=========================================================")
        
        pilihan = input("Pilih menu (1/2/3): ").strip()

        if pilihan == "1":
            tampilkan_peta()
        elif pilihan == "2":
            navigasi_detail()
        elif pilihan == "3":
            print("Terima kasih telah menggunakan sistem navigasi. Semangat kuliah!")
            break
        else:
            print("Pilihan tidak valid. Silakan coba lagi.")
        print()

if __name__ == "__main__":
    main()