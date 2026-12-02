import os
def ORIG(R):
    U, AT, DS = R + '/ui_model/atlas/', R + '/atlas/', R + '/ui_model/dialog_shots/'
    ORIG = {'home': U + 'H_home.png', 'menu': AT + 'menu_top.png', 'menu_l1': AT + 'menu_pelna_konfiguracja_gora.png', 'kociol': U + 'L0_0_screen.png', 'palnik': U + 'L0_1_screen.png', 'co1': U + 'L0_2_screen.png', 'co2': U + 'L0_3_screen.png', 'cwu': U + 'L0_6_screen.png',
            'solary': U + 'L0_7_screen.png', 'bufor': U + 'L0_8_screen.png', 'kaskada': U + 'LC_9_screen.png', 'magazyn': U + 'LC_10_screen.png', 'kociol_set': U + 'L0_0_settings.png', 'co1_set': U + 'L0_2_settings.png', 'cwu_set': U + 'L0_6_settings.png', 'palnik_set': U + 'L0_1_settings.png',
            'cfg': AT + 'konfiguracja.png', 'pin': AT + 'dialog_pin.png', 'fuel': AT + 'dialog_paliwo.png', 'power': U + 'zasilanie.png'}
    return ORIG
