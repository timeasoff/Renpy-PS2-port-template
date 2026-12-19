label ch1:
    # При портировании замените этот блок началом первой главы.
    if config.developer and not config.first_part_label:
        call test_ch from _call_template_test_ch
    return
