    # Helper to find photo
    def get_foto_0_for_row(row):
        ceu_name = row['CEU_Nome_Abreviado']
        activity_name = row.get(b'Nome da atividade (EX: AE - PR\xc3\x8dtICAS CORPORAIS - HIDROGIN\xc3\x81STICA)'.decode('utf-8', errors='ignore'), 'Atividade Desconhecida')
        # Wait, the column name might have the weird characters from before_loop.
        # Let's extract it safely by checking what's in row
        act_key = [k for k in row.keys() if 'Nome da atividade' in k]
        if act_key:
            activity_name = row[act_key[0]]

        hora_inicio = row['Hora_Inicio']
        hora_fim = row['Hora_Fim']
        
        base_ceu_dir = None
        if os.path.exists(config.DIR_FOTOS):
            for ceu_folder in os.listdir(config.DIR_FOTOS):
                if fuzz.ratio(normalize_string(ceu_folder), normalize_string(ceu_name)) > 80:
                    base_ceu_dir = os.path.join(config.DIR_FOTOS, ceu_folder)
                    break
                    
        foto_dir = None
        pasta_horario = f"Atividades das {hora_inicio} às {hora_fim}"
        # We might need to encode this as well if it causes issues, but f-strings are fine in python3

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
        metodo_encontrado = ""

        if foto_dir and os.path.exists(foto_dir):
            norm_target_act = normalize_string(activity_name)
            
            matched_exact = []
            for filename in os.listdir(foto_dir):
                if filename.lower().endswith(('.jpg', '.jpeg', '.png')):
                    norm_file = normalize_string(extract_base_photo_name(filename))
                    if norm_file == norm_target_act:
                        matched_exact.append(filename)
            
            if matched_exact:
                matched_exact.sort()
                foto_0_path = os.path.join(foto_dir, matched_exact[0])
                metodo_encontrado = "Busca Padrão"
            else:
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
                        metodo_encontrado = f"Fuzzy Match ({melhor_score}%)"
                        
        return foto_0_path, pasta_horario, metodo_encontrado

    for i in range(0, len(df_sorted), 2):
        row_left = df_sorted.iloc[i]
        
        ceu_left = row_left['CEU_Nome_Abreviado']
        act_key_left = [k for k in row_left.keys() if 'Nome da atividade' in k]
        act_left = row_left[act_key_left[0]] if act_key_left else 'Atividade Desconhecida'
        horario_left = row_left['Horario_Atividade_Final']
        resp_left = row_left['Responsavel']
        data_left = row_left['Data_Formatada']
        
        foto_left, pasta_horario_left, metodo_left = get_foto_0_for_row(row_left)
        if foto_left:
            used_photos.add(os.path.normpath(foto_left))
            success_report.append({'CEU': ceu_left, 'Horario': pasta_horario_left, 'Atividade': act_left, 'Status': 'SUCESSO', 'Metodo': metodo_left})
        else:
            success_report.append({'CEU': ceu_left, 'Horario': pasta_horario_left, 'Atividade': act_left, 'Status': 'FALHA', 'Metodo': ''})
            
        texto_left = f'Foto {photo_counter}. Atividade "{act_left} ({horario_left})" (Fonte: {resp_left}, CEU {ceu_left}, {data_left}).'
        photo_counter += 1
        
        has_right = (i + 1) < len(df_sorted)
        foto_right = None
        texto_right = ""
        
        if has_right:
            row_right = df_sorted.iloc[i+1]
            ceu_right = row_right['CEU_Nome_Abreviado']
            act_key_right = [k for k in row_right.keys() if 'Nome da atividade' in k]
            act_right = row_right[act_key_right[0]] if act_key_right else 'Atividade Desconhecida'
            horario_right = row_right['Horario_Atividade_Final']
            resp_right = row_right['Responsavel']
            data_right = row_right['Data_Formatada']
            
            foto_right, pasta_horario_right, metodo_right = get_foto_0_for_row(row_right)
            if foto_right:
                used_photos.add(os.path.normpath(foto_right))
                success_report.append({'CEU': ceu_right, 'Horario': pasta_horario_right, 'Atividade': act_right, 'Status': 'SUCESSO', 'Metodo': metodo_right})
            else:
                success_report.append({'CEU': ceu_right, 'Horario': pasta_horario_right, 'Atividade': act_right, 'Status': 'FALHA', 'Metodo': ''})
                
            texto_right = f'Foto {photo_counter}. Atividade "{act_right} ({horario_right})" (Fonte: {resp_right}, CEU {ceu_right}, {data_right}).'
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
        if foto_left and os.path.exists(foto_left):
            img0_stream = process_and_rotate_image(foto_left)
            p0.add_run().add_picture(img0_stream, width=Cm(7.5))
        else:
            p0.add_run("[FOTO NÃO ENCONTRADA]")

        p1 = row_img.cells[1].paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if has_right:
            if foto_right and os.path.exists(foto_right):
                img1_stream = process_and_rotate_image(foto_right)
                p1.add_run().add_picture(img1_stream, width=Cm(7.5))
            else:
                p1.add_run("[FOTO NÃO ENCONTRADA]")

        row_cap = table.add_row()
        row_cap.height = Cm(3.7)
        row_cap.height_rule = WD_ROW_HEIGHT_RULE.EXACTLY
        
        row_cap.cells[0].width = Cm(7.97)
        row_cap.cells[1].width = Cm(7.97)
        row_cap.cells[0].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        row_cap.cells[1].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER

        p_cap0 = row_cap.cells[0].paragraphs[0]
        p_cap0.add_run(texto_left)
        style_caption_paragraph(p_cap0)

        p_cap1 = row_cap.cells[1].paragraphs[0]
        if has_right:
            p_cap1.add_run(texto_right)
            style_caption_paragraph(p_cap1)
