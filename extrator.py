import argparse
import csv
import json
import re
from pathlib import Path


def extrair_texto_pdf(caminho: Path) -> str:
    try:
        from pypdf import PdfReader  # type: ignore
        leitor = PdfReader(str(caminho))
        return "\n".join((pagina.extract_text() or "") for pagina in leitor.pages).strip()
    except ImportError:
        return "[Aviso: instale 'pypdf' para ler PDFs: pip install pypdf]"


def ler_documento(caminho: Path) -> str:
    ext = caminho.suffix.lower()
    if ext == ".txt":
        return caminho.read_text(encoding="utf-8-sig", errors="replace").strip()
    if ext == ".csv":
        with open(caminho, "r", newline="", encoding="utf-8-sig") as f:
            linhas = list(csv.reader(f))
        return "\n".join(" | ".join(linha) for linha in linhas).strip()
    if ext == ".pdf":
        return extrair_texto_pdf(caminho)
    return f"[Formato {ext or 'sem extensao'} ainda nao suportado]"


def extrair_campos(texto: str) -> dict[str, list[str]]:
    datas = re.findall(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b|\b\d{4}-\d{2}-\d{2}\b", texto)
    valores = re.findall(r"(?:R\$|US\$|\$|€)?\s*\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})", texto)
    return {
        "datas": list(dict.fromkeys(d.strip() for d in datas)),
        "valores": list(dict.fromkeys(v.strip() for v in valores)),
    }


def filtrar_palavras(linhas: list[str], palavras_str: str) -> list[str]:
    termos = [p.strip().lower() for p in palavras_str.split(",") if p.strip()]
    if not termos:
        return linhas
    return [ln for ln in linhas if any(t in ln.lower() for t in termos)]


def salvar_csv(caminho_csv: Path, linhas: list[str], campos: dict[str, list[str]]) -> None:
    with open(caminho_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["tipo", "conteudo"])
        for d in campos.get("datas", []):
            writer.writerow(["data", d])
        for v in campos.get("valores", []):
            writer.writerow(["valor", v])
        for ln in linhas:
            writer.writerow(["linha", ln])


def main() -> int:
    parser = argparse.ArgumentParser(description="Extrator de informacoes de documentos")
    parser.add_argument("--arquivo", required=True, help="Caminho do arquivo (.pdf, .txt, .csv)")
    parser.add_argument("--contem", default="", help="Filtra linhas que contenham o texto")
    parser.add_argument("--palavras", default="", help="Palavras-chave separadas por virgula")
    parser.add_argument("--campos", action="store_true", help="Extrai datas e valores encontrados")
    parser.add_argument("--saida", default="", help="Salva o resultado em arquivo JSON")
    parser.add_argument("--csv", default="", help="Exporta datas, valores e linhas para CSV")
    args = parser.parse_args()

    caminho = Path(args.arquivo)
    if not caminho.exists() or not caminho.is_file():
        print(f"Erro: arquivo nao encontrado: {caminho}")
        return 1

    texto = ler_documento(caminho)
    linhas = [ln.strip() for ln in texto.splitlines() if ln.strip()]
    if args.contem.strip():
        termo = args.contem.lower()
        linhas = [ln for ln in linhas if termo in ln.lower()]
    linhas = filtrar_palavras(linhas, args.palavras)

    campos = extrair_campos("\n".join(linhas)) if (args.campos or args.csv.strip()) else {"datas": [], "valores": []}

    resultado = {
        "arquivo": str(caminho),
        "total_linhas": len(linhas),
        "linhas": linhas,
        **({"campos": campos} if args.campos else {}),
    }

    for ln in linhas[:15]:
        print(f"- {ln}")
    print(f"Linhas encontradas: {len(linhas)}")

    if args.campos:
        print("Datas:", ", ".join(campos["datas"]) or "nenhuma")
        print("Valores:", ", ".join(campos["valores"]) or "nenhum")

    if args.saida.strip():
        Path(args.saida).write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Salvo em: {args.saida}")

    if args.csv.strip():
        salvar_csv(Path(args.csv), linhas, campos)
        print(f"CSV salvo em: {args.csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
