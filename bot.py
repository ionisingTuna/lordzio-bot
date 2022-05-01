import pyautogui
import math
import time

CONFIDENCE_VAL = 0.7
#most_common_heading = []
last_heading = [500,500]

i = 0
while True:
    i += 1
    time.sleep(0.1)
    respawn_position = pyautogui.locateCenterOnScreen('respawn.png', confidence=CONFIDENCE_VAL)
    if respawn_position != None:
        pyautogui.moveTo(respawn_position)
        pyautogui.click()
    out_of_bounds_position = pyautogui.locateCenterOnScreen('out_of_bounds.png', confidence=CONFIDENCE_VAL)
    if out_of_bounds_position != None:
        player_position = pyautogui.locateCenterOnScreen('player_1.png', confidence=CONFIDENCE_VAL)
        if player_position == None:
            player_position = pyautogui.locateCenterOnScreen('player_2.png', confidence=CONFIDENCE_VAL)
        if player_position == None:
            player_position = pyautogui.locateCenterOnScreen('player_3.png', confidence=CONFIDENCE_VAL)
        if player_position != None:
            print("found player")
        back_heading = [player_position[0], player_position[1]]
        pop_last_heading = last_heading.pop()
        if pop_last_heading == None:
            print('pop_last_heading is empty')
            pop_last_heading = [500,500]
        pyautogui.moveTo(back_heading[0]-math.floor(pop_last_heading[0]/2), back_heading[1]-math.floor(pop_last_heading[1]/2))
    #most_common_heading.append(playerposition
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
        last_heading.append(ore_position)
        continue
    if coin_position == None:
        print("Couldn't find coin")
    if coin_position != None:
        print("Found coin")
        pyautogui.moveTo(coin_position)
        last_heading.append(coin_position)
        if i % 10 == 0:
            house_menu_position = pyautogui.locateCenterOnScreen('house_1.png',confidence=CONFIDENCE_VAL)
            pyautogui.moveTo(house_menu_position)
            pyautogui.click()
            pyautogui.moveTo(coin_position)
            pyautogui.click()
    if i % 5 == 0:
        soldier_menu_position = pyautogui.locateCenterOnScreen('soldier_menu_1.png', confidence=CONFIDENCE_VAL)
        pyautogui.moveTo(soldier_menu_position)
        for j in range(10):
            pyautogui.click()
    if i % 6 == 0:
        pyautogui.click(button="right")
        
