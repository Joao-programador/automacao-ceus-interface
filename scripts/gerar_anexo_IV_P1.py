import pandas as pd
import os
import sys
from pathlib import Path
from datetime import datetime
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL, WD_ROW_HEIGHT_RULE
from docx.enum.section import WD_ORIENT
from docx.oxml.ns import nsdecls
from docx.oxml import parse_xml
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

# Adiciona o diretório pai ao sys.path para importar o config
sys.path.append(str(Path(__file__).resolve().parent.parent))
import config

INPUT_FILE = os.path.join(config.DIR_PLANILHAS, config.NOME_PLANILHA_MASTER)
OUT_DIR = config.DIR_SAIDAS_MES

def clean_ceu_name(full_ceu_name):
    if isinstance(full_ceu_name, str):
        full_ceu_name = full_ceu_name.strip().replace('\xa0', ' ').upper()
        for key, value in config.CEU_VISTORIADORES.items():
            if key in full_ceu_name:
                return key.title() # e.g. "Vila Alpina"
    return "Desconhecido"

def set_cell_background(cell, hex_color):
    """ Define a cor de fundo da célula """
    cell_properties = cell._element.tcPr
    if cell_properties is None:
        cell_properties = OxmlElement('w:tcPr')
        cell._element.append(cell_properties)
    shading = OxmlElement('w:shd')
    shading.set(qn('w:fill'), hex_color)
    cell_properties.append(shading)

def format_cell_text(cell, text, bold=False, align="center"):
    # Formatação de texto - limpa 15.0 para 15
    if pd.isna(text):
        val_str = ""
    elif isinstance(text, float) and text.is_integer():
        val_str = str(int(text))
    else:
        val_str = str(text).strip()

    cell.text = val_str
    
    for paragraph in cell.paragraphs:
        if align == "center":
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif align == "left":
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        for run in paragraph.runs:
            run.font.name = 'Aptos'
            run.font.size = Pt(10)
            run.font.bold = bold
            run.font.color.rgb = RGBColor(0, 0, 0)

def main():
    print(f"=== Gerando Anexo IV (P1) - Frequência ===")
    print(f"Lendo dados de: {INPUT_FILE}")
    if not os.path.exists(INPUT_FILE):
        print(f"ERRO: Arquivo não encontrado: {INPUT_FILE}")
        return

    df = config.get_dataframe(INPUT_FILE, keep_default_na=False)
    
    # Filtrar e Renomear Colunas para o Anexo IV
    desired_columns_mapping = {
        'escolha o ceu da visita': 'Escolha o CEU da visita:',
        'data da realização da visita': 'Insira a data da realização da visita:',
        'código da atividade': 'Insira o código da atividade:',
        'nome da atividade': 'Nome da atividade:',
        'se outra, especificar': 'Se outra, especificar:',
        'dia da semana previsto': 'Dia da semana previsto:',
        'horário início previsto': 'Horário início previsto:',
        'horário fim previsto': 'Horário fim previsto:',
        'frequência de usuários prevista': 'Frequência de usuários prevista:',
        'frequência de usuários aferida': 'Frequência de usuários aferida:'
    }
    
    final_cols = []
    rename_dict = {}
    
    for key, short_name in desired_columns_mapping.items():
        found = False
        for col in df.columns:
            clean_col = col.replace('\xa0', ' ').lower()
            if key.lower() in clean_col:
                final_cols.append(col)
                rename_dict[col] = short_name
                found = True
                break
        if not found:
            print(f"AVISO: Coluna referente a '{key}' não encontrada na planilha!")

    if len(final_cols) >= 8:  # Se achou as colunas principais
        df = df[final_cols].rename(columns=rename_dict)
    
    # Formatação rigorosa de Data e Horário
    for col in df.columns:
        if 'data' in col.lower():
            # Formata para DD/MM/YYYY
            df[col] = pd.to_datetime(df[col], errors='coerce').dt.strftime('%d/%m/%Y')
        elif 'horário' in col.lower() or 'horario' in col.lower():
            # Formata para HH:MM
            def format_time(v):
                if pd.isna(v): return ""
                try:
                    return pd.to_datetime(str(v)).strftime('%H:%M')
                except:
                    # Fallback para string se não for datetime parseable
                    v_str = str(v).strip()
                    return v_str[:5] if len(v_str) >= 5 and ":" in v_str else v_str
            df[col] = df[col].apply(format_time)

    col_ceu = df.columns[0]
    data_cols = df.columns[1:]
    
    # Criar documento Word
    doc = Document()
    
    # Alterar orientação para PAISAGEM
    for section in doc.sections:
        new_width, new_height = section.page_height, section.page_width
        section.orientation = WD_ORIENT.LANDSCAPE
        section.page_width = new_width
        section.page_height = new_height
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)
        section.left_margin = Cm(2.0)
        section.right_margin = Cm(2.0)

    # Agrupar por CEU
    unique_ceus = df[col_ceu].dropna().unique()
    
    table_counter = config.ANEXO_IV_START_TABLE_COUNTER
    MAX_COLS_PER_TABLE = config.ANEXO_IV_MAX_COLS_PER_TABLE

    for full_ceu_name in unique_ceus:
        if pd.isna(full_ceu_name) or str(full_ceu_name).strip() == "":
            continue
            
        ceu_short = clean_ceu_name(full_ceu_name)
        df_ceu = df[df[col_ceu] == full_ceu_name].copy()
        
        horario_col_name = None
        for col in data_cols:
            if 'horário início' in col.lower() or 'horario inicio' in col.lower():
                horario_col_name = col
                break
                
        if not horario_col_name:
            print(f"Aviso: Coluna de 'Horário início previsto' não encontrada para o CEU {ceu_short}. Pulando...")
            continue
            
        # Converter para tempo
        def safe_time(val):
            if pd.isna(val): return ""
            try:
                return val.strftime('%H:%M')
            except:
                return str(val).strip()[:5]

        df_ceu['SortTime'] = df_ceu[horario_col_name].apply(safe_time)
        df_ceu = df_ceu[df_ceu['SortTime'] != ""] # Remove linhas sem horário
        df_ceu = df_ceu.sort_values(by='SortTime')
        
        horarios_unicos = df_ceu['SortTime'].unique()
        
        for idx, hr in enumerate(horarios_unicos):
            df_horario = df_ceu[df_ceu['SortTime'] == hr]
            
            # Divide as atividades em chunks de até MAX_COLS_PER_TABLE
            total_activities = len(df_horario)
            chunks = [df_horario.iloc[i:i + MAX_COLS_PER_TABLE] for i in range(0, total_activities, MAX_COLS_PER_TABLE)]
            
            for chunk_idx, df_chunk in enumerate(chunks):
                # Garante que cada tabela fique em uma nova página (exceto a primeira do documento)
                if table_counter > config.ANEXO_IV_START_TABLE_COUNTER:
                    doc.add_page_break()
                
                p_title = doc.add_paragraph()
                p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
                
                p_title.add_run(f"Tabela {table_counter}. Planilha das verificações in loco de conformidade dos materiais e equipamentos do CEU {ceu_short} – {idx+1}º horário.").font.italic = True
                for r in p_title.runs:
                    r.font.name = 'Aptos'
                    r.font.size = Pt(10)
                
                table_counter += 1
                
                n_activities = len(df_chunk)
                n_cols = 1 + n_activities
                n_rows = 1 + len(data_cols)
                
                table = doc.add_table(rows=n_rows, cols=n_cols)
                table.style = 'Table Grid'
                table.autofit = False
                
                header_cell = table.cell(0, 0)
                for c in range(1, n_cols):
                    header_cell.merge(table.cell(0, c))
                    
                format_cell_text(header_cell, full_ceu_name, bold=True, align="center")
                set_cell_background(header_cell, "F4B084") # Laranja
                
                for r_idx, label in enumerate(data_cols):
                    row = table.rows[r_idx + 1]
                    
                    if 'nome da atividade' in label.lower():
                        row.height_rule = WD_ROW_HEIGHT_RULE.AUTO
                    else:
                        row.height = Cm(1.2)
                        row.height_rule = WD_ROW_HEIGHT_RULE.EXACTLY
                        
                    label_cell = row.cells[0]
                    format_cell_text(label_cell, label, bold=True, align="left")
                    set_cell_background(label_cell, "D9D9D9") # Cinza
                    label_cell.width = Cm(4.5)
                
                for col_idx, (_, act_row) in enumerate(df_chunk.iterrows(), start=1):
                    for r_idx, label in enumerate(data_cols):
                        row = table.rows[r_idx + 1]
                        data_cell = row.cells[col_idx]
                        
                        val = act_row[label]
                        if pd.isna(val) or str(val).strip() == "":
                            val_str = ""
                        else:
                            val_str = str(val)
                            
                        format_cell_text(data_cell, val_str, bold=False, align="center")
                        data_cell.width = Cm(4.0)
                
                doc.add_paragraph()

    os.makedirs(OUT_DIR, exist_ok=True)
    out_file = os.path.join(OUT_DIR, f"05 - P1 - Anexo IV - Frequencia de Usuarios - {config.MES_ANO}.docx")
    try:
        doc.save(out_file)
        print(f"\nDocumento Word gerado com sucesso em:\n{out_file}")
    except PermissionError:
        import time
        out_file = os.path.join(OUT_DIR, f"05 - P1 - Anexo IV - Frequencia de Usuarios - {config.MES_ANO}_v{int(time.time())}.docx")
        doc.save(out_file)
        print(f"\n[AVISO] O arquivo original estava aberto. Documento salvo como:\n{out_file}")

if __name__ == '__main__':
    main()
