"""Testes de norm, merge e do UID do .ics. Na raiz: python -m unittest discover -s tests"""
import re
import unittest
from datetime import date

from gamecal import Game, build_ics, merge, norm

HOJE = date(2027, 6, 15)

# nome, data, norm, UID. Estes valores não podem mudar: quem já exportou ficaria com eventos duplicados.
REFERENCIA = [
    ("Ananta", "2027-01-15", "ananta", "b451b62c341ec9aaf8b6"),
    ("Sturmjäger", "2027-01-14", "sturmjger", "698c6647d4a14c34825d"),
    ("战国·与伍同行", "2027-01-03", "战国与伍同行", "5bec881dc5fff26d864e"),
    ("无尽的冒险2", "2027-01-05", "无尽的冒险2", "2854a35c0a1d3eb79c59"),
    ("弃神遗境 Demo", "2027-01-04", "弃神遗境demo", "df28f4631759fcd7c2fc"),
    ("战舰卡牌：冲突海域 Demo", "2027-01-04", "战舰卡牌冲突海域demo", "b4644bd94b3f658cde63"),
    ("Святки", "2027-01-06", "святки", "73bd58c4b38ce8ba4fde"),
    ("薪上人 Salaryman", "2027-01-10", "salaryman", "7427c8cfac51d5f75e00"),
    ("Öoo", "2027-01-10", "oo", "aaea46dc5852d9460203"),
    ("Quỷ", "2027-01-10", "qu", "5c2d5b5ea34a2346f9bd"),
    ("原神™", "2027-01-10", "原神", "06b6b3f6f7c8d74a8f4f"),
    ("Maﬁa", "2027-01-10", "maa", "552e37dfe221210ebcb5"),
    ("师父 Sifu", "2027-01-10", "sifu", "3bdcd7b3bd99532e5b8f"),
]


def uids(games):
    return re.findall(r"^UID:(.+)@gamecal\r$", build_ics(games), re.M)


class Nomes(unittest.TestCase):
    def test_norm_da_tabela(self):
        for nome, _, esperado, _ in REFERENCIA:
            with self.subTest(nome):
                self.assertEqual(norm(nome), esperado)

    def test_uid_da_tabela_no_ics(self):
        for nome, dia, _, uid in REFERENCIA:
            with self.subTest(nome):
                self.assertEqual(uids([Game(nome, dia)]), [uid])

    def test_parte_latina_que_identifica_o_jogo_manda(self):
        for nome, esperado in [("师父 Sifu", "sifu"), ("薪上人 Salaryman", "salaryman"), ("荷莱Horae", "horae")]:
            with self.subTest(nome):
                self.assertEqual(norm(nome), esperado)
        self.assertEqual(len(merge([Game("Sifu", "2027-01-10")], [Game("师父 Sifu", "2027-01-10")])), 1)

    def test_parte_latina_generica_nao_basta(self):
        for resto in ("", " 2", " Demo", " DEMO2", " Playtest", " Remake", " VII"):
            with self.subTest(resto):
                self.assertNotEqual(norm("战国" + resto), norm("三国" + resto))

    def test_nome_latino_generico_nao_muda(self):
        self.assertEqual([norm(n) for n in ("Demo", "The X", "V 2", "Öoo")], ["demo", "thex", "v2", "oo"])

    def test_marca_registrada_nao_muda_o_jogo(self):
        for enfeite in ("™", "®", "©", "℠", "™\ufe0f", " ®\ufe0f", "ᵀᴹ"):
            with self.subTest(enfeite):
                self.assertEqual(norm("原神" + enfeite), norm("原神"))
                self.assertEqual(len(merge([Game("原神" + enfeite, "2027-01-10")], [Game("原神", "2027-01-10")])), 1)

    def test_simbolo_que_distingue_o_jogo_fica(self):
        self.assertEqual([norm("冒険㊤"), norm("冒険㊦")], ["冒険上", "冒険下"])
        self.assertNotEqual(norm("काल 2"), norm("कला 2"))  # só as vogais mudam

    def test_maiuscula_grega(self):
        self.assertEqual({norm(n) for n in ("ΘΕΟΣ Demo", "θεος Demo", "ΘΕΟΣ™ DEMO")}, {"θεοσdemo"})

    def test_nome_latino_com_letra_rara_nao_muda(self):
        for nome, esperado in [("ＡＢＣ 7", "7"), ("DOOM ᵀᴹ", "doom"), ("3ª", "3"), ("𝕏", "")]:
            with self.subTest(nome):
                self.assertEqual(norm(nome), esperado)

    def test_jogos_diferentes_em_outro_alfabeto_no_mesmo_dia(self):
        for a, b in [("战国·与伍同行", "无尽的冒险"),
                     ("弃神遗境 Demo", "战舰卡牌：冲突海域 Demo")]:
            with self.subTest(a):
                r = merge([Game(a, "2027-01-04")], [Game(b, "2027-01-04")])
                self.assertEqual([g.name for g in r], [a, b])
                self.assertEqual(len(set(uids(r))), 2)


class Datas(unittest.TestCase):
    def test_jogo_por_sair_nao_herda_data_antiga(self):
        for dia in ("2004-09-14", "2026-12-31"):
            for antigo_primeiro in (False, True):
                with self.subTest(dia=dia, antigo_primeiro=antigo_primeiro):
                    novo = Game("Fable", date_text="TBA", sources=["Wikipedia"])
                    antigo = Game("Fable", dia, sources=["RAWG"])
                    listas = ([antigo], [novo]) if antigo_primeiro else ([novo], [antigo])
                    r = merge(*listas, today=HOJE)
                    self.assertEqual(len(r), 2)
                    self.assertEqual((novo.date, novo.date_text, novo.sources), (None, "TBA", ["Wikipedia"]))
                    self.assertEqual((antigo.date, antigo.sources), (dia, ["RAWG"]))

    def test_sem_data_casa_com_ano_atual_e_seguinte(self):
        # 2027-01-01 já passou em HOJE: o que vale é o ano.
        for dia in ("2027-01-01", "2027-12-31", "2028-03-01"):
            for datado_primeiro in (False, True):
                with self.subTest(dia=dia, datado_primeiro=datado_primeiro):
                    novo, datado = Game("Fable", date_text="TBA"), Game("Fable", dia, date_text=dia)
                    listas = ([datado], [novo]) if datado_primeiro else ([novo], [datado])
                    r = merge(*listas, today=HOJE)
                    self.assertEqual([(g.date, g.date_text) for g in r], [(dia, dia)])

    def test_sem_data_pula_o_antigo_e_casa_com_o_novo(self):
        r = merge([Game("Fable", "2004-09-14", sources=["RAWG"])],
                  [Game("Fable", date_text="TBA", sources=["Wikipedia"])],
                  [Game("Fable", "2027-10-01", sources=["Steam"])], today=HOJE)
        self.assertEqual([(g.date, g.sources) for g in r],
                         [("2004-09-14", ["RAWG"]), ("2027-10-01", ["Wikipedia", "Steam"])])

    def test_prefere_quem_tem_a_data_certa(self):
        r = merge([Game("Fable", date_text="TBA"), Game("Fable", "2027-10-01")], [Game("Fable", "2027-10-01")], today=HOJE)
        self.assertEqual([g.date for g in r].count("2027-10-01"), 1)
        virada = merge([Game("Fable", date_text="TBA")], [Game("Fable", "2026-12-31")], [Game("Fable", "2027-01-01")], today=HOJE)
        self.assertEqual([g.date for g in virada], [None, "2026-12-31"])

    def test_sem_today_usa_o_dia_real(self):
        ano = date.today().year
        self.assertEqual(len(merge([Game("Fable")], [Game("Fable", f"{ano + 1}-01-01")])), 1)
        self.assertEqual(len(merge([Game("Fable")], [Game("Fable", f"{ano - 1}-12-31")])), 2)

    def test_os_dois_sem_data(self):
        r = merge([Game("Fable", date_text="TBA")], [Game("Fable", date_text="Q4")])
        self.assertEqual([g.date_text for g in r], ["TBA"])

    def test_os_dois_com_data_ate_um_dia(self):
        self.assertEqual([g.date for g in merge([Game("Fable", "2004-09-14")], [Game("Fable", "2004-09-15")])],
                         ["2004-09-14"])
        self.assertEqual(len(merge([Game("Fable", "2027-09-14")], [Game("Fable", "2027-09-16")])), 2)


class Campos(unittest.TestCase):
    def test_merge_preenche_sem_sobrescrever(self):
        a = Game("Fable", date_text="TBA", platforms=["PC"], genre="RPG", sources=["Wikipedia"], pop=3)
        b = Game("FABLE!", "2027-10-01", "Oct 1", ["PC", "Xbox Series"], "jogo", "Ação", "Playground",
                 "Xbox", "https://exemplo", ["RAWG"], 90)
        r = merge([a], [b], today=HOJE)
        self.assertEqual(r, [Game("Fable", "2027-10-01", "Oct 1", ["PC", "Xbox Series"], "jogo", "RPG",
                                  "Playground", "Xbox", "https://exemplo", ["Wikipedia", "RAWG"], 90)])
        self.assertIs(r[0], a)


if __name__ == "__main__":
    unittest.main()
