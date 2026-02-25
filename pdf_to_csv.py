"""
Parser de PDFs de Cartão de Crédito para CSV usando PDFPlumber.

Uso:
    python pdf_to_csv.py --pasta "C:\\Users\\maria\\Downloads\\2602 - Interfaces API Omie x Bancos"
    python pdf_to_csv.py --pasta "C:\\Users\\maria\\Downloads\\2602 - Interfaces API Omie x Bancos" --saida resultado.csv
    python pdf_to_csv.py --pasta "C:\\Users\\maria\\Downloads\\2602 - Interfaces API Omie x Bancos" --um-por-pdf

Opções:
    --pasta     Caminho para a pasta raiz com subpastas de cartões
    --saida     Nome do arquivo CSV de saída (padrão: extrato_cartoes.csv)
    --um-por-pdf  Gera um CSV separado para cada PDF encontrado
    --debug     Mostra informações detalhadas sobre extração
"""

import pdfplumber
import csv
import os
import argparse
import re
from pathlib import Path
from datetime import datetime


# ---------------------------------------------------------------------------
# Utilitários gerais
# ---------------------------------------------------------------------------

def limpar_texto(texto: str) -> str:
    """Remove espaços extras e caracteres de controle."""
    if texto is None:
        return ""
    return " ".join(str(texto).split())


def detectar_data(texto: str):
    """Tenta extrair uma data de uma string no formato DD/MM/AAAA ou DD/MM/AA."""
    padroes = [
        r"\b(\d{2}/\d{2}/\d{4})\b",
        r"\b(\d{2}/\d{2}/\d{2})\b",
    ]
    for p in padroes:
        m = re.search(p, texto)
        if m:
            return m.group(1)
    return ""


def detectar_valor(texto: str):
    """
    Tenta extrair um valor monetário de uma string.
    Aceita formatos: 1.234,56  |  1234.56  |  R$ 1.234,56
    Retorna a string normalizada com ponto como separador decimal.
    """
    # Remove símbolo de moeda
    texto = re.sub(r"R\$\s*", "", texto)
    # Formato brasileiro: 1.234,56
    m = re.search(r"-?\d{1,3}(?:\.\d{3})*,\d{2}", texto)
    if m:
        valor = m.group(0).replace(".", "").replace(",", ".")
        return valor
    # Formato americano / já sem separador de milhar
    m = re.search(r"-?\d+\.\d{2}", texto)
    if m:
        return m.group(0)
    return ""


# ---------------------------------------------------------------------------
# Extração de tabelas com PDFPlumber
# ---------------------------------------------------------------------------

def extrair_tabelas(pdf_path: str, debug: bool = False):
    """
    Extrai todas as tabelas de todas as páginas do PDF.
    Retorna lista de listas de listas: [pagina][linha][celula].
    """
    todas = []
    with pdfplumber.open(pdf_path) as pdf:
        for num_pag, pagina in enumerate(pdf.pages, start=1):
            tabelas = pagina.extract_tables()
            if tabelas:
                if debug:
                    print(f"  Pág {num_pag}: {len(tabelas)} tabela(s) encontrada(s)")
                todas.extend(tabelas)
            elif debug:
                print(f"  Pág {num_pag}: nenhuma tabela detectada")
    return todas


def normalizar_tabelas(tabelas, arquivo_origem: str, tipo_cartao: str):
    """
    Converte as tabelas brutas em linhas de dicionário para o CSV final.
    A primeira linha não-vazia de cada tabela é tratada como cabeçalho.
    """
    linhas_csv = []

    for tabela in tabelas:
        # Filtra linhas completamente vazias
        linhas_validas = [
            [limpar_texto(c) for c in linha]
            for linha in tabela
            if any(c for c in linha if c and str(c).strip())
        ]
        if not linhas_validas:
            continue

        cabecalho = linhas_validas[0]
        for linha in linhas_validas[1:]:
            # Garante que a linha tem o mesmo número de colunas do cabeçalho
            while len(linha) < len(cabecalho):
                linha.append("")

            registro = {
                "arquivo": os.path.basename(arquivo_origem),
                "tipo_cartao": tipo_cartao,
            }
            for i, col in enumerate(cabecalho):
                chave = col if col else f"coluna_{i+1}"
                registro[chave] = linha[i] if i < len(linha) else ""

            linhas_csv.append(registro)

    return linhas_csv


# ---------------------------------------------------------------------------
# Fallback: extração de texto linha a linha
# ---------------------------------------------------------------------------

def extrair_texto_como_tabela(pdf_path: str, debug: bool = False):
    """
    Quando não há tabelas detectáveis, extrai o texto bruto e tenta montar
    linhas no formato: data | descrição | valor | parcela (melhor esforço).
    """
    PADRAO_LINHA = re.compile(
        r"(?P<data>\d{2}/\d{2}/\d{2,4})\s+"
        r"(?P<descricao>.+?)\s+"
        r"(?P<parcela>\d+/\d+)?\s*"
        r"(?P<valor>-?[\d.,]+)\s*$"
    )

    linhas_csv = []
    with pdfplumber.open(pdf_path) as pdf:
        for num_pag, pagina in enumerate(pdf.pages, start=1):
            texto = pagina.extract_text() or ""
            for linha_texto in texto.splitlines():
                linha_texto = linha_texto.strip()
                m = PADRAO_LINHA.match(linha_texto)
                if m:
                    linhas_csv.append({
                        "data": m.group("data"),
                        "descricao": limpar_texto(m.group("descricao")),
                        "parcela": m.group("parcela") or "",
                        "valor": detectar_valor(m.group("valor")),
                        "linha_bruta": linha_texto,
                    })
                elif debug and linha_texto:
                    print(f"    [sem match] {linha_texto[:80]}")

    return linhas_csv


# ---------------------------------------------------------------------------
# Processamento de um único PDF
# ---------------------------------------------------------------------------

def processar_pdf(pdf_path: str, tipo_cartao: str, debug: bool = False):
    """Processa um PDF e retorna lista de dicionários prontos para CSV."""
    if debug:
        print(f"\n→ Processando: {pdf_path}")

    tabelas = extrair_tabelas(pdf_path, debug=debug)

    if tabelas:
        registros = normalizar_tabelas(tabelas, pdf_path, tipo_cartao)
        if debug:
            print(f"  Total de linhas extraídas (tabelas): {len(registros)}")
    else:
        if debug:
            print("  Fallback: extração via texto linha a linha")
        registros_texto = extrair_texto_como_tabela(pdf_path, debug=debug)
        # Adiciona colunas de metadados
        registros = []
        for r in registros_texto:
            r["arquivo"] = os.path.basename(pdf_path)
            r["tipo_cartao"] = tipo_cartao
            registros.append(r)
        if debug:
            print(f"  Total de linhas extraídas (texto): {len(registros)}")

    return registros


# ---------------------------------------------------------------------------
# Escrita de CSV
# ---------------------------------------------------------------------------

def salvar_csv(registros, caminho_saida: str):
    """Salva lista de dicionários em um arquivo CSV."""
    if not registros:
        print(f"  Nenhum dado para salvar em {caminho_saida}")
        return

    # Coleta todos os campos únicos mantendo ordem de inserção
    campos = list(dict.fromkeys(k for r in registros for k in r.keys()))

    with open(caminho_saida, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(registros)

    print(f"  Salvo: {caminho_saida} ({len(registros)} linha(s))")


# ---------------------------------------------------------------------------
# Varredura de pastas
# ---------------------------------------------------------------------------

def listar_pdfs(pasta_raiz: str):
    """
    Percorre recursivamente a pasta raiz e retorna lista de tuplas
    (caminho_pdf, nome_subpasta) onde nome_subpasta é o tipo do cartão.
    """
    resultado = []
    raiz = Path(pasta_raiz)
    for pdf in raiz.rglob("*.pdf"):
        # O tipo do cartão é o nome da subpasta imediatamente abaixo da raiz
        partes_relativas = pdf.relative_to(raiz).parts
        tipo_cartao = partes_relativas[0] if len(partes_relativas) > 1 else "Raiz"
        resultado.append((str(pdf), tipo_cartao))
    return resultado


# ---------------------------------------------------------------------------
# Ponto de entrada
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Converte PDFs de cartão de crédito para CSV usando PDFPlumber."
    )
    parser.add_argument(
        "--pasta",
        required=True,
        help="Caminho para a pasta raiz com subpastas de cartões",
    )
    parser.add_argument(
        "--saida",
        default="extrato_cartoes.csv",
        help="Nome do arquivo CSV de saída (padrão: extrato_cartoes.csv)",
    )
    parser.add_argument(
        "--um-por-pdf",
        action="store_true",
        help="Gera um CSV separado para cada PDF processado",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Exibe informações detalhadas durante o processamento",
    )
    args = parser.parse_args()

    pdfs = listar_pdfs(args.pasta)
    if not pdfs:
        print(f"Nenhum PDF encontrado em: {args.pasta}")
        return

    print(f"Encontrados {len(pdfs)} PDF(s) para processar.\n")

    todos_registros = []

    for pdf_path, tipo_cartao in pdfs:
        registros = processar_pdf(pdf_path, tipo_cartao, debug=args.debug)

        if args.um_por_pdf:
            nome_base = Path(pdf_path).stem
            saida_individual = str(Path(args.saida).parent / f"{nome_base}.csv")
            salvar_csv(registros, saida_individual)
        else:
            todos_registros.extend(registros)

    if not args.um_por_pdf:
        salvar_csv(todos_registros, args.saida)

    print("\nProcessamento concluído.")


if __name__ == "__main__":
    main()
