import pytest
import requests

from pages.inscricoes_page import InscricoesPage


@pytest.fixture(autouse=True)
def resetar_inscricoes(base_url):
    resp = requests.post(f"{base_url}/api/reset", json={}, timeout=5)
    assert resp.status_code == 200


def test_ct_b01_inscricao_valida(driver, base_url):
    pagina = InscricoesPage(driver, base_url).abrir()
    pagina.inscrever("  Maria Oliveira  ", "maria@ads.local", "1")

    assert pagina.mensagem_sucesso() == "Inscrição realizada"
    pagina.aguardar_quantidade_na_lista(1)
    itens = pagina.textos_da_lista()
    assert len(itens) == 1
    assert "Maria Oliveira / maria@ads.local / curso 1" in itens[0]


def test_ct_b02_mesmo_email_em_outro_curso(driver, base_url):
    r = requests.post(
        f"{base_url}/api/inscricoes",
        json={"nome": "Maria Oliveira", "email": "maria@ads.local", "curso": 1},
        timeout=5,
    )
    assert r.status_code == 201

    pagina = InscricoesPage(driver, base_url).abrir()
    pagina.aguardar_quantidade_na_lista(1)

    pagina.inscrever("Maria Oliveira", "maria@ads.local", "2")

    assert pagina.mensagem_sucesso() == "Inscrição realizada"
    pagina.aguardar_quantidade_na_lista(2)
    itens = "\n".join(pagina.textos_da_lista())
    assert "curso 1" in itens and "curso 2" in itens


def test_ct_b03_nome_vazio_rejeitado(driver, base_url):
    pagina = InscricoesPage(driver, base_url).abrir()
    pagina.inscrever("   ", "joao@ads.local", "1")

    assert pagina.mensagem_erro() == "Nome deve ter de 3 a 60 caracteres"
    assert pagina.quantidade_na_lista() == 0


def test_ct_b04_email_invalido_rejeitado(driver, base_url):
    pagina = InscricoesPage(driver, base_url).abrir()
    pagina.inscrever("Joao Santos", "email-sem-arroba.com", "1")

    assert pagina.mensagem_erro() == "E-mail inválido"
    assert pagina.quantidade_na_lista() == 0


def test_ct_b05_curso_ausente_rejeitado(driver, base_url):
    pagina = InscricoesPage(driver, base_url).abrir()
    pagina.inscrever("Joao Santos", "joao@ads.local", "")

    assert pagina.mensagem_erro() == "Curso obrigatório"
    assert pagina.quantidade_na_lista() == 0


@pytest.mark.parametrize(
    "tamanho,espera_sucesso",
    [
        (2, False),
        (3, True),
        (60, True),
        (61, False),
    ],
)
def test_ct_b06_a_b09_valores_limite_nome(driver, base_url, tamanho, espera_sucesso):
    nome_teste = "A" * tamanho
    email_teste = f"limite{tamanho}@ads.local"

    pagina = InscricoesPage(driver, base_url).abrir()
    pagina.inscrever(nome_teste, email_teste, "1")

    if espera_sucesso:
        assert pagina.mensagem_sucesso() == "Inscrição realizada"
        pagina.aguardar_quantidade_na_lista(1)
        assert pagina.quantidade_na_lista() == 1
    else:
        assert pagina.mensagem_erro() == "Nome deve ter de 3 a 60 caracteres"
        assert pagina.quantidade_na_lista() == 0


def test_ct_b10_duplicidade_maiusculas_e_espacos(driver, base_url):
    r = requests.post(
        f"{base_url}/api/inscricoes",
        json={"nome": "Aluno Um", "email": "aluno@ads.local", "curso": 1},
        timeout=5,
    )
    assert r.status_code == 201

    pagina = InscricoesPage(driver, base_url).abrir()
    pagina.aguardar_quantidade_na_lista(1)

    pagina.inscrever("Aluno Duplicado", "  ALUNO@ADS.LOCAL  ", "1")

    assert pagina.mensagem_erro() == "Inscrição já existente"
    assert pagina.quantidade_na_lista() == 1


def test_ct_b11_lotacao_terceira_inscricao_rejeitada(driver, base_url):
    for idx in (1, 2):
        r = requests.post(
            f"{base_url}/api/inscricoes",
            json={"nome": f"Inscrito {idx}", "email": f"vaga{idx}@ads.local", "curso": 3},
            timeout=5,
        )
        assert r.status_code == 201

    pagina = InscricoesPage(driver, base_url).abrir()
    pagina.aguardar_quantidade_na_lista(2)

    pagina.inscrever("Terceiro Candidato", "terceiro@ads.local", "3")

    assert pagina.mensagem_erro() == "Curso sem vagas"
    assert pagina.quantidade_na_lista() == 2
    assert all("terceiro@ads.local" not in t for t in pagina.textos_da_lista())


def test_ct_b12_cancelamento_seguido_de_nova_inscricao(driver, base_url):
    for idx in (1, 2):
        r = requests.post(
            f"{base_url}/api/inscricoes",
            json={"nome": f"Aluno {idx}", "email": f"aluno{idx}@ads.local", "curso": 1},
            timeout=5,
        )
        assert r.status_code == 201

    pagina = InscricoesPage(driver, base_url).abrir()
    pagina.aguardar_quantidade_na_lista(2)

    pagina.cancelar_inscricao(1)
    assert pagina.mensagem_sucesso() == "Inscrição cancelada"
    assert pagina.quantidade_na_lista() == 1

    pagina.inscrever("Novo Aluno", "novo@ads.local", "1")
    assert pagina.mensagem_sucesso() == "Inscrição realizada"
    pagina.aguardar_quantidade_na_lista(2)
    assert any("novo@ads.local" in t for t in pagina.textos_da_lista())
