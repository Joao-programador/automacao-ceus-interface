import os
import sys
from pathlib import Path
from pypdf import PdfWriter, PdfReader
from PIL import Image

# Adiciona o diretório pai ao sys.path para importar o config
sys.path.append(str(Path(__file__).resolve().parent.parent))
import config

def main():
    print("=== Automatizador de PDF e Imagens (Anexo III - Produto 4) ===")
    
    source_dir = config.DIR_VIL_DIGITAL
    final_pdf_name = f"03 - P4 - Anexo III - Documentacao VIL - {config.MES_ANO}.pdf"
    
    if not os.path.exists(source_dir):
        print(f"Pasta de entrada não encontrada: {source_dir}")
        return

    files = sorted(os.listdir(source_dir))
    if not files:
        print("Nenhum arquivo encontrado para mesclagem.")
        return

    merger = PdfWriter()
    temp_pdfs = []
    items_processed = 0

    print(f"Lendo arquivos em: {source_dir}")

    for file in files:
        file_path = os.path.join(source_dir, file)
        if file.startswith("~$") or os.path.isdir(file_path):
            continue

        ext = file.lower().split('.')[-1]

        if ext == 'pdf':
            print(f"Adicionando PDF: {file}")
            try:
                merger.append(file_path)
                items_processed += 1
            except Exception as e:
                print(f"Erro ao ler o PDF {file}: {e}")

        elif ext in ['png', 'jpg', 'jpeg']:
            print(f"Adicionando imagem: {file}")
            try:
                img = Image.open(file_path)
                img_converted = img.convert('RGB')
                temp_pdf_path = os.path.join(source_dir, f"temp_{items_processed}_{file}.pdf")
                img_converted.save(temp_pdf_path)
                
                merger.append(temp_pdf_path)
                temp_pdfs.append(temp_pdf_path)
                items_processed += 1
            except Exception as e:
                print(f"Erro ao converter imagem {file}: {e}")

    if items_processed > 0:
        out_dir = config.DIR_SAIDAS_MES
        os.makedirs(out_dir, exist_ok=True)
        final_pdf_path = os.path.join(out_dir, final_pdf_name)
        
        with open(final_pdf_path, "wb") as f:
            merger.write(f)
        merger.close()

        for temp_file in temp_pdfs:
            if os.path.exists(temp_file):
                os.remove(temp_file)

        print(f"\nSucesso! Arquivo gerado em: {final_pdf_path}")
    else:
        print("Nenhum arquivo válido (PDF/Imagem) foi processado.")

if __name__ == "__main__":
    main()
