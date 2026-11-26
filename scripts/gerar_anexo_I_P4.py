import pandas as pd
import os
import re
import sys
from pathlib import Path
from datetime import datetime
import io

from docx import Document
from docx.shared import Cm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ROW_HEIGHT_RULE, WD_CELL_VERTICAL_ALIGNMENT
from PIL import Image, ExifTags
from thefuzz import fuzz

sys.path.append(str(Path(__file__).resolve().parent.parent))
import config

INPUT_EXCEL = os.path.join(config.DIR_PLANILHAS, config.NOME_PLANILHA_MASTER)

def process_and_rotate_image(image_path):
    try:
        img = Image.open(image_path)
        # Check EXIF
        for orientation in ExifTags.TAGS.keys():
            if ExifTags.TAGS[orientation] == 'Orientation':
                break
        try:
            exif = dict(img._getexif().items())
            if exif[orientation] == 3:
                img = img.rotate(180, expand=True)
            elif exif[orientation] == 6:
                img = img.rotate(270, expand=True)
            elif exif[orientation] == 8:
                img = img.rotate(90, expand=True)
        except (AttributeError, KeyError, IndexError):
            pass

        # Check vertical
        width, height = img.size
        if height > width:
            img = img.rotate(90, expand=True)

        img_buffer = io.BytesIO()
        fmt = img.format if img.format else 'JPEG'
        if fmt.upper() == 'JPEG' and img.mode in ('RGBA', 'P'):
            img = img.convert('RGB')
        img.save(img_buffer, format=fmt)
        img_buffer.seek(0)
        return img_buffer
    except Exception as e:
        print(f"Erro ao processar imagem {image_path}: {e}")
        return image_path

def clean_ceu_name(full_ceu_name):
    if isinstance(full_ceu_name, str):
        full_ceu_name = full_ceu_name.strip().replace('\xa0', ' ').upper()
        for ceu_short in config.CEU_VISTORIADORES.keys():
            if ceu_short in full_ceu_name:
                return ceu_short.title() if ceu_short != "JOSÉ BONIFÁCIO" else "José Bonifácio"
    return "Desconhecido"

def get_responsible(ceu_short):
    return config.CEU_VISTORIADORES.get(ceu_short.upper(), "Responsável Desconhecido")

def normalize_string(text):
    if pd.isna(text): return ""
    return re.sub(r'[^A-Z0-9]', '', str(text).upper())

def extract_base_photo_name(filename):
    base = re.sub(r'_\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}_\d\.(jpg|png|jpeg)$', '', filename, flags=re.IGNORECASE)
    base = re.sub(r'_\d\.(jpg|png|jpeg)$', '', base, flags=re.IGNORECASE)
    return base

def set_document_margins(document):
    for section in document.sections:
        section.top_margin = Cm(3.5)
        section.bottom_margin = Cm(2.0)
        section.left_margin = Cm(3.0)
        section.right_margin = Cm(2.0)

def main():
    print(f"=== Gerando Anexo I (P4) - Relatório Fotográfico ===")
    print(f"Lendo dados de: {INPUT_EXCEL}")
    
    if not os.path.exists(INPUT_EXCEL):
        print(f"ERRO: Arquivo não encontrado: {INPUT_EXCEL}")
        return

    df = config.get_dataframe(INPUT_EXCEL)

    desired_columns_mapping = {
        'escolha o ceu da visita': 'Escolha o CEU da visita:',
        'data da realização da visita': 'Insira a data da realização da visita:',
        'horário início aferido': 'Horário início aferido (EX:10:00):',
        'horário fim aferido': 'Horário fim aferido (EX:10:00):',
        'horário início previsto': 'Horário início previsto (EX:10:00):',
        'horário fim previsto': 'Horário fim previsto (EX:10:00):',
        'frequência de usuários aferida': 'Frequência de usuários aferida:',
        'nome da atividade': 'Nome da atividade (EX: AE - PRÁTICAS CORPORAIS - HIDROGINÁSTICA)'
    }
    
    orig_columns = list(df.columns)
    df.columns = [str(c).strip().replace('\xa0', ' ').lower() for c in df.columns]
    
    col_map = {}
    for lower_key, original_expected in desired_columns_mapping.items():
        matched = [c for c in df.columns if lower_key in c]
        if matched:
            col_map[matched[0]] = original_expected
    
    df.rename(columns=col_map, inplace=True)
    df.columns = [c if c in desired_columns_mapping.values() else orig_columns[i] for i, c in enumerate(df.columns)]

    if 'Escolha o CEU da visita:' not in df.columns:
        print("ERRO: Colunas mapeadas não encontradas. Verifique a planilha mestre.")
        return

    df['CEU_Nome_Abreviado'] = df['Escolha o CEU da visita:'].apply(clean_ceu_name)
    df['Responsavel'] = df['CEU_Nome_Abreviado'].apply(get_responsible)
    
    df['Data_Formatada'] = pd.to_datetime(df['Insira a data da realização da visita:'], errors='coerce').dt.strftime('%d/%m/%Y')
    df['Data_Formatada'].fillna(datetime.now().strftime('%d/%m/%Y'), inplace=True)

    def format_time(time_val):
        if pd.isna(time_val): return None
        return str(time_val).strip()
    
    df['Hora_Inicio'] = df.get('Horário início aferido (EX:10:00):', df.get('Horário início aferido\xa0(EX:10:00):')).apply(format_time)
    df['Hora_Fim'] = df.get('Horário fim aferido (EX:10:00):', df.get('Horário fim aferido\xa0(EX:10:00):')).apply(format_time)
    
    # Fallback para previsto
    df['Hora_Inicio'].fillna(df.get('Horário início previsto (EX:10:00):', df.get('Horário início previsto\xa0(EX:10:00):')).apply(format_time), inplace=True)
    df['Hora_Fim'].fillna(df.get('Horário fim previsto (EX:10:00):', df.get('Horário fim\xa0previsto (EX:10:00):')).apply(format_time), inplace=True)

    df['Horario_Atividade_Final'] = df.apply(
        lambda row: f"{row['Hora_Inicio']} às {row['Hora_Fim']}" if pd.notna(row['Hora_Inicio']) and pd.notna(row['Hora_Fim']) else "Horário não informado",
        axis=1
    )

    df['frequencia_valida'] = pd.to_numeric(df['Frequência de usuários aferida:'], errors='coerce')
    df_filtered = df[(df['frequencia_valida'].notna()) & (df['frequencia_valida'] > 0)].copy()

    df_sorted = df_filtered.sort_values(by=['CEU_Nome_Abreviado', 'Hora_Inicio']).reset_index(drop=True)

    doc = Document()
    set_document_margins(doc)
    
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Aptos'
    font.size = Pt(10)

    photo_counter = 1

    table = doc.add_table(rows=0, cols=2)
    table.style = 'Table Grid'
    
    def style_caption_paragraph(paragraph):
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(12)
        paragraph.paragraph_format.line_spacing = 1.5
        for run in paragraph.runs:
            run.font.name = 'Aptos'
            run.font.size = Pt(10)
            run.font.italic = True
            
    used_photos = set()
    success_report = []

    for _, row in df_sorted.iterrows():
        ceu_name = row['CEU_Nome_Abreviado']
        activity_name = row.get('Nome da atividade (EX: AE - PRÁTICAS CORPORAIS - HIDROGINÁSTICA)', 'Atividade Desconhecida')

        hora_inicio = row['Hora_Inicio']
        hora_fim = row['Hora_Fim']
        horario_completo = row['Horario_Atividade_Final']
        responsavel = row['Responsavel']
        data_visita = row['Data_Formatada']

        # Procurar a pasta do CEU de forma robusta
        base_ceu_dir = None
        if os.path.exists(config.DIR_FOTOS):
            for ceu_folder in os.listdir(config.DIR_FOTOS):
                # Usar thefuzz para comparar
                if fuzz.ratio(normalize_string(ceu_folder), normalize_string(ceu_name)) > 80:
                    base_ceu_dir = os.path.join(config.DIR_FOTOS, ceu_folder)
                    break
                    
        foto_dir = None
        pasta_horario = f"Atividades das {hora_inicio} às {hora_fim}"

        if base_ceu_dir and os.path.exists(base_ceu_dir):
            try:
                h_in = int(hora_inicio.split(':')[0])
                h_out = int(hora_fim.split(':')[0])
            except:
                h_in, h_out = None, None
            
            for folder in os.listdir(base_ceu_dir):
                folder_path = os.path.join(base_ceu_dir, folder)
                if os.path.isdir(folder_path):
                    nums = re.findall(r'\d+', folder)
                    if h_in is not None and h_out is not None and len(nums) >= 2:
                        if int(nums[0]) == h_in and int(nums[1]) == h_out:
                            foto_dir = folder_path
                            pasta_horario = folder
                            break

        foto_0_path = None
        foto_1_path = None
        metodo_encontrado = ""

        if foto_dir and os.path.exists(foto_dir):
            norm_target_act = normalize_string(activity_name)
            
            # Tentar Exata
            matched_exact = []
            for filename in os.listdir(foto_dir):
                if filename.lower().endswith(('.jpg', '.jpeg', '.png')):
                    norm_file = normalize_string(extract_base_photo_name(filename))
                    if norm_file == norm_target_act:
                        matched_exact.append(filename)
            
            if matched_exact:
                matched_exact.sort()
                foto_0_path = os.path.join(foto_dir, matched_exact[0])
                if len(matched_exact) >= 2:
                    foto_1_path = os.path.join(foto_dir, matched_exact[1])
                metodo_encontrado = "Busca Padrão"
            else:
                # Tentar Fuzzy
                melhor_score = 0
                melhor_base = ""
                for filename in os.listdir(foto_dir):
                    if filename.lower().endswith(('.jpg', '.jpeg', '.png')):
                        norm_file = normalize_string(extract_base_photo_name(filename))
                        score = fuzz.partial_ratio(norm_target_act, norm_file)
                        if score > melhor_score and score > 80:
                            melhor_score = score
                            melhor_base = extract_base_photo_name(filename)
                
                if melhor_base:
                    matched_fuzzy = []
                    for filename in os.listdir(foto_dir):
                        if filename.lower().endswith(('.jpg', '.jpeg', '.png')):
                            if melhor_base in filename:
                                matched_fuzzy.append(filename)
                    
                    if matched_fuzzy:
                        matched_fuzzy.sort()
                        foto_0_path = os.path.join(foto_dir, matched_fuzzy[0])
                        if len(matched_fuzzy) >= 2:
                            foto_1_path = os.path.join(foto_dir, matched_fuzzy[1])
                        metodo_encontrado = f"Fuzzy Match ({melhor_score}%)"

        if foto_0_path:
            used_photos.add(os.path.normpath(foto_0_path))
        if foto_1_path:
            used_photos.add(os.path.normpath(foto_1_path))

        if not foto_0_path or not foto_1_path:
            print(f"AVISO: Fotos incompletas para '{activity_name}' em '{ceu_name}' (Horário: {pasta_horario})")
            success_report.append({'CEU': ceu_name, 'Horario': pasta_horario, 'Atividade': activity_name, 'Status': 'FALHA PARCIAL', 'Metodo': metodo_encontrado})
        else:
            print(f"SUCESSO: Fotos para '{activity_name}' em '{ceu_name}' (Horário: {pasta_horario}) - Método: {metodo_encontrado}")
            success_report.append({'CEU': ceu_name, 'Horario': pasta_horario, 'Atividade': activity_name, 'Status': 'SUCESSO', 'Metodo': metodo_encontrado})

        texto_foto_0 = f'Foto {photo_counter}. Atividade "{activity_name} ({horario_completo})" (Fonte: {responsavel}, CEU {ceu_name}, {data_visita}).'
        photo_counter += 1
        texto_foto_1 = f'Foto {photo_counter}. Detalhe dos materiais e equipamentos da atividade "{activity_name} ({horario_completo})" (Fonte: {responsavel}, CEU {ceu_name}, {data_visita}).'
        photo_counter += 1

        row_img = table.add_row()
        row_img.height = Cm(6)
        row_img.height_rule = WD_ROW_HEIGHT_RULE.EXACTLY
        
        row_img.cells[0].width = Cm(7.97)
        row_img.cells[1].width = Cm(7.97)
        row_img.cells[0].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        row_img.cells[1].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        
        p0 = row_img.cells[0].paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if foto_0_path and os.path.exists(foto_0_path):
            img0_stream = process_and_rotate_image(foto_0_path)
            p0.add_run().add_picture(img0_stream, width=Cm(7.5))
        else:
            p0.add_run("[FOTO 0 NÃO ENCONTRADA]")

        p1 = row_img.cells[1].paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if foto_1_path and os.path.exists(foto_1_path):
            img1_stream = process_and_rotate_image(foto_1_path)
            p1.add_run().add_picture(img1_stream, width=Cm(7.5))
        else:
            p1.add_run("SEM USO DE MATERIAIS")

        row_cap = table.add_row()
        row_cap.height = Cm(3.7)
        row_cap.height_rule = WD_ROW_HEIGHT_RULE.EXACTLY
        
        row_cap.cells[0].width = Cm(7.97)
        row_cap.cells[1].width = Cm(7.97)
        row_cap.cells[0].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        row_cap.cells[1].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER

        p_cap0 = row_cap.cells[0].paragraphs[0]
        p_cap0.add_run(texto_foto_0)
        style_caption_paragraph(p_cap0)

        p_cap1 = row_cap.cells[1].paragraphs[0]
        p_cap1.add_run(texto_foto_1)
        style_caption_paragraph(p_cap1)

    # 3. Relatório de Sucesso
    df_sucesso = pd.DataFrame(success_report)
    out_sucesso = os.path.join(config.DIR_SAIDAS_MES, f"98 - P4 - Anexo I - Log de Sucesso - {config.MES_ANO}.xlsx")
    os.makedirs(config.DIR_SAIDAS_MES, exist_ok=True)
    df_sucesso.to_excel(out_sucesso, index=False)

    # 4. Relatório de Órfãs
    orphans = []
    for root, dirs, files in os.walk(config.DIR_FOTOS):
        for file in files:
            if file.lower().endswith(('.jpg', '.jpeg', '.png')):
                full_path = os.path.normpath(os.path.join(root, file))
                if full_path not in used_photos:
                    orphans.append({'Arquivo': file, 'Pasta': root})
    
    df_orphans = pd.DataFrame(orphans)
    out_orphans = os.path.join(config.DIR_SAIDAS_MES, f"99 - P4 - Anexo I - Log de Fotos Orfas - {config.MES_ANO}.xlsx")
    df_orphans.to_excel(out_orphans, index=False)

    os.makedirs(config.DIR_SAIDAS_MES, exist_ok=True)
    out_file = os.path.join(config.DIR_SAIDAS_MES, f"01 - P4 - Anexo I - Relatorio Fotografico - {config.MES_ANO}.docx")
    try:
        doc.save(out_file)
        print(f"\nDocumento Word gerado com sucesso em:\n{out_file}")
    except PermissionError:
        import time
        out_file = os.path.join(config.DIR_SAIDAS_MES, f"01 - P4 - Anexo I - Relatorio Fotografico - {config.MES_ANO}_v{int(time.time())}.docx")
        doc.save(out_file)
        print(f"\n[AVISO] Salvo como:\n{out_file}")

if __name__ == '__main__':
    main()
