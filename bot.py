import pyautogui
import time

CONFIDENCE_VAL = 0.9

while True:
    time.sleep(0.1)
    ore_position = pyautogui.locateCenterOnScreen('ore_1.png', confidence=CONFIDENCE_VAL)
    coin_position = pyautogui.locateCenterOnScreen('coin_1.png', confidence=CONFIDENCE_VAL)
    if ore_position == None:
        print("Couldn't find ore")
    if ore_position != None:
        print("Found ore")
        mine_menu_position = pyautogui.locateCenterOnScreen('mine_menu_1.png', confidence=CONFIDENCE_VAL)
        pyautogui.moveTo(mine_menu_position)
        pyautogui.click()
        ore_position = pyautogui.locateCenterOnScreen('ore_1.png', confidence=CONFIDENCE_VAL)
        pyautogui.moveTo(ore_position)
        pyautogui.click()
        continue
    if coin_position == None:
        print("Couldn't find coin")
    if coin_position != None:
        print("Found coin")
        pyautogui.moveTo(coin_position)
