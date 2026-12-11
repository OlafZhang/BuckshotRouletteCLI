from color import cText

ALL_ITEM_LIST_STRING_TRANS = {
    "handSaw": "Handsaw",
    "magnifyingGlass": "Magnifying Glass",
    "handcuffs": "Handcuffs",
    "cigarette": "Cigarette Pack",
    "beer": "Beer",
    "phone": "Burner Phone",
    "adrenaline": "Adrenaline",
    "inverter": "Inverter",
    "expiredMedicine": "Expired Medicine",
}

ALL_ITEM_LIST_EXPLANATION_TRANS = {
    "handSaw": "Shotgun deals 2 damage on the next shot.",
    "magnifyingGlass": "Check the current shell in the chamber.",
    "handcuffs": "Dealer skips the next turn (cannot be chained).",
    "cigarette": "Takes the edge off. Regain 1 health.",
    "beer": "Racks the shotgun. Ejects the current shell.",
    "phone": "A mysterious voice reveals a future shell in the chamber.",
    "adrenaline": "Steal an item from the opponent and use it immediately.",
    "inverter": "Swaps the polarity of the current shell in the chamber.",
    "expiredMedicine": "50% chance to regain 2 health, or lose 1 health.",
}

LANG_DEALER = "DEALER"
LANG_PLAYER = "YOU"
LANG_SELF = "SELF"
LANG_DEVIL = "DEVIL"

LANG_ENTRY_TITLE = "Buckshot Roulette in CLI"
LANG_ENTRY_SUBTITLE_1 = "Original Author: Mike Klubnika"
LANG_ENTRY_SELECT_1 = "Tutorial Mode (no pills)"
LANG_ENTRY_SELECT_2 = "Normal Mode (pills)"
LANG_ENTRY_SELECT_3 = "Exit"

LANG_INVALID_CHOICE = "Invalid choice. Please try again."
LANG_PRESS_ENTER = "Press Enter to continue..."
LANG_CONFIRM_QUIT_GAME = "Abandon the current game and return to the main menu?"

LANG_DESK_YOUR_TURN = "YOUR TURN"
LANG_DESK_DEALER_TURN = "DEALER TURN"
LANG_DESK_DAMAGE_UP = "DAMAGE x2"
LANG_DESK_LAST_SHOT = "Last"

LANG_SOUND_CLINK = f"*{cText('click', 'yellow')}*"
LANG_SOUND_BOOM = f"*{cText('BOOM!', 'red')}*"

LANG_YOU_DIED = "YOU DIED."
LANG_YOU_WIN = " wins!"

LANG_ASK_SIGN_WAIVER = "PLEASE SIGN THE WAIVER."
LANG_SIGN_WAIVER_EXPLANATION = "[English letters only, length 1-6]: "
LANG_SIGN_WAIVER_INVALID_LEN = "Name length must be between 1 and 6 letters."
LANG_SIGN_WAIVER_INVALID_CHAR = "Name can only contain English letters."
LANG_SIGN_WAIVER_FORBIDDEN = "You cannot use that name."

LANG_SAY_HELLO_ATHEAD = "WELCOME, "
LANG_SAY_HELLO_ATTAIL = "."
LANG_TAKE_SEAT = "TAKE A SEAT..."

LANG_BULLET_LIVE = f"{cText('LIVE', 'red')}."
LANG_BULLET_BLANK = f"{cText('blank', 'cyan')}."
LANG_HOW_UNFORTUNATE_RED = f"{cText('How unfortunate...', 'red')}"
LANG_DEALER_VERY_INTERSTING = f"[{LANG_DEVIL}]: VERY INTERESTING..."

LANG_PLAYER_HAD_USE_HANDSAW = f"You've already used a {cText('Handsaw', 'yellow')}."
LANG_PLAYER_USE_HANDSAW = f"You use your {cText('Handsaw', 'yellow')}."
LANG_PLAYER_USE_HANDSAW_EXPLANATION = (
    f"Converts the shotgun into a sawed-off shotgun that deals 2 damage if the shell is {cText('LIVE', 'red')}."
)
LANG_PLAYER_USE_MAGNIFYINGGLASS = f"You use your {cText('Magnifying Glass', 'yellow')}."
LANG_PLAYER_USE_MAGNIFYINGGLASS_EXPLANATION_1 = "Hmm..."
LANG_PLAYER_USE_MAGNIFYINGGLASS_EXPLANATION_2 = "You see a..."
LANG_PLAYER_USE_HANDCUFFS = f"You use your {cText('Handcuffs', 'yellow')}."
LANG_PLAYER_USE_HANDCUFFS_EXPLANATION = f"{LANG_DEALER} will miss its next turn."
LANG_PLAYER_USE_CIGARETTE = f"You use your {cText('Cigarette Pack', 'yellow')}."
LANG_PLAYER_USE_CIGARETTE_EXPLANATION = f"You regain {cText('1', 'green')} health."
LANG_PLAYER_USE_CIGARETTE_FULL = "Your health is already full."
LANG_PLAYER_USE_BEER = f"You use your {cText('Beer', 'yellow')}."
LANG_PLAYER_USE_BEER_EXPLANATION = "Ejecting..."
LANG_PLAYER_USE_PHONE = f"You use your {cText('Burner Phone', 'yellow')}."
LANG_PLAYER_USE_PHONE_EXPLANATION_ATHEAD = "Shell #"
LANG_PLAYER_USE_PHONE_EXPLANATION_ATTAIL = " is..."
LANG_PLAYER_USE_ADRENALINE = f"You use your {cText('Adrenaline', 'yellow')}."
LANG_PLAYER_USE_INVERTER = f"You use your {cText('Inverter', 'yellow')}."
LANG_PLAYER_USE_INVERTER_EXPLANATION = "The current shell's polarity has been swapped."
LANG_PLAYER_USE_EXPIREDMEDICINE = f"You use your {cText('Expired Medicine', 'yellow')}."
LANG_PLAYER_USE_EXPIREDMEDICINE_EXPLANATION_SUCCESS_ATHEAD = "You regain "
LANG_PLAYER_USE_EXPIREDMEDICINE_EXPLANATION_SUCCESS_ATTAIL = " health."
LANG_PLAYER_USE_EXPIREDMEDICINE_EXPLANATION_FAIL_ATHEAD = "You lose "
LANG_PLAYER_USE_EXPIREDMEDICINE_EXPLANATION_FAIL_ATTAIL = " health."

LANG_DEALER_USE_EXPIREDMEDICINE = f"{LANG_DEVIL} takes an {cText('Expired Medicine', 'yellow')}."
LANG_DEALER_USE_EXPIREDMEDICINE_SUCCESS_ATHEAD = f"{LANG_DEVIL} regains "
LANG_DEALER_USE_EXPIREDMEDICINE_SUCCESS_ATTAIL = " health."
LANG_DEALER_USE_EXPIREDMEDICINE_FAIL = f"{LANG_DEVIL} collapses to the floor."
LANG_DEALER_USE_EXPIREDMEDICINE_FAIL_ATHEAD = f"{LANG_DEVIL} loses "
LANG_DEALER_USE_EXPIREDMEDICINE_FAIL_ATTAIL = " health."
LANG_DEALER_USE_CIGARETTE = f"{LANG_DEVIL} calmly lights a {cText('Cigarette', 'yellow')}..."
LANG_DEALER_USE_CIGARETTE_HEAL = f"{LANG_DEVIL} regains {cText('1', 'green')} health."
LANG_DEALER_USE_CIGARETTE_NOTHING = "But nothing happened."
LANG_DEALER_USE_ADRENALINE = f"{LANG_DEVIL} smashes an {cText('Adrenaline', 'yellow')} on the floor."
LANG_DEALER_RAP_EXPIREDMEDICINE = f"and steals your {cText('Expired Medicine', 'yellow')}."
LANG_DEALER_RAP_HANDCUFFS = f"and steals your {cText('Handcuffs', 'yellow')}."
LANG_DEALER_RAP_PHONE = f"and steals your {cText('Burner Phone', 'yellow')}."
LANG_DEALER_RAP_BEER = f"and steals your {cText('Beer', 'yellow')}."
LANG_DEALER_RAP_CIGARETTE = f"and steals your {cText('Cigarette', 'yellow')}."
LANG_DEALER_RAP_INVERTER = f"and steals your {cText('Inverter', 'yellow')}."
LANG_DEALER_RAP_HANDSAW = f"and steals your {cText('Handsaw', 'yellow')}."
LANG_DEALER_RAP_MAGNIFYINGGLASS = f"and steals your {cText('Magnifying Glass', 'yellow')}."
LANG_DEALER_USE_MAGNIFYINGGLASS = f"{LANG_DEVIL} uses a {cText('Magnifying Glass', 'yellow')}."
LANG_DEALER_USE_PHONE = f"{LANG_DEVIL} {cText('dials', 'yellow')} the future."
LANG_DEALER_USE_BEER = f"{LANG_DEVIL} drinks a can of {cText('Beer', 'yellow')}, ejecting a shell."
LANG_DEALER_USE_BEER_IS_LIVE = f"It's a {cText('LIVE', 'red')} shell."
LANG_DEALER_USE_BEER_IS_BLANK = f"It's a {cText('blank', 'cyan')} shell."
LANG_DEALER_USE_HANDCUFFS = f"{LANG_DEVIL} uses {cText('Handcuffs', 'yellow')} and cuffs you to the table."
LANG_DEALER_USE_HANDCUFFS_EXPLANATION = f"You will {cText('miss your next turn', 'red')}."
LANG_DEALER_USE_INVERTER = f"{LANG_DEVIL} smashes an {cText('Inverter', 'yellow')} with force."
LANG_DEALER_USE_HANDSAW = f"{LANG_DEVIL} saws off the shotgun barrel with a {cText('Handsaw', 'yellow')}."
LANG_DEALER_RAISE_GUN = f"{LANG_DEVIL} raises the shotgun."
LANG_DEALER_AIM_YOU = f"{cText('AIMS AT YOU', 'red')}."
LANG_DEALER_AIM_SELF = f"{cText('Aims at itself', 'yellow')}."

LANG_ROUND_THIS_ATHEAD = "Round "
LANG_ROUND_THIS_ATTAIL = ", "
LANG_ROUND_TOTAL_ATHEAD = "Total "
LANG_ROUND_TOTAL_ATTAIL = "."
LANG_HEALTH_ATHEAD = ""
LANG_HEALTH_ATTAIL = " health each."
LANG_ITEM_ATHEAD = ""
LANG_ITEM_ATTAIL = " item(s) each."
LANG_ITEM_OUT_OF_SPACE = f"You are {cText('OUT OF SPACE', 'red')}."
LANG_ITEM_PLAYER_GET_ATHEAD = "You got: "
LANG_ITEM_PLAYER_GET_ATTAIL = "."
LANG_BULLET_SHOW_LIVE_ATHEAD = ""
LANG_BULLET_SHOW_BLANK_ATHEAD = ""
LANG_BULLET_SHOW_LIVE_ATTAIL = " LIVE"
LANG_BULLET_SHOW_BLANK_ATTAIL = " blank"
LANG_BULLET_RELOADING = "Out of shells, reloading."

LANG_PLAYER_BEEN_SKIP = f"You {cText('missed your turn', 'red')}."
LANG_DEALER_BEEN_SKIP = f"{LANG_DEALER} {cText('missed its turn', 'red')}."
LANG_PLAYER_SELECT_ITEM_OR_SHOOT = "Item #, +/s to shoot, ? help, q quit: "
LANG_PLAYER_SELECT_YES = "Use it"
LANG_PLAYER_SELECT_NO = "Cancel"
LANG_PLAYER_HELP_TITLE = "[Item Guide]"
LANG_PLAYER_HELP_DEALER_ITEMS = f"{LANG_DEALER}'s current items:"
LANG_PLAYER_HELP_PLAYER_ITEMS = "Your current items:"
LANG_PLAYER_HELP_NONE = "(none)"

LANG_PLAYER_ADRENALINE_FAIL_NOT_ITEM = (
    f"Cannot use {cText('Adrenaline', 'yellow')} because the {LANG_DEALER} has no items."
)
LANG_PLAYER_ADRENALINE_FAIL_NO_STEALABLE = (
    f"The {LANG_DEALER} has no stealable items; {cText('Adrenaline', 'yellow')} stays in your bag."
)
LANG_PLAYER_ADRENALINE_SELECT_ITEM = (
    f"Enter the {LANG_DEALER}'s item # to steal (press Enter to give up and lose your {cText('Adrenaline', 'yellow')}): "
)
LANG_PLAYER_ADRENALINE_FAIL_ADRENALINE = f"You cannot steal {cText('Adrenaline', 'yellow')}."
LANG_PLAYER_ADRENALINE_FAIL_HANDSAW = f"You cannot steal the {cText('Handsaw', 'yellow')}."
LANG_PLAYER_ADRENALINE_FAIL_HANDCUFFS = f"You cannot steal {cText('Handcuffs', 'yellow')}."
LANG_PLAYER_ADRENALINE_FAIL_HANDCUFFS_REASON = f"{LANG_DEALER} cannot be cuffed right now; "
LANG_PLAYER_ADRENALINE_FAIL_HANDSAW_REASON = "The shotgun is already sawed-off; "

LANG_AGAIN_IF_SHOT_SELF_BLANK = (
    f"Shooting yourself with a {cText('blank', 'cyan')} skips the Dealer's turn."
)
LANG_PLAYER_AIM_TARGET = f"{cText('SELECT A TARGET', 'red')}."
LANG_PLAYER_AIM_INPUT = "Your choice: "
LANG_PLAYER_AIM_TARGET_SELF = "You turn the gun on yourself."
LANG_PLAYER_AIM_TARGET_DEALER = f"You turn the gun on the {LANG_DEALER}."
LANG_PLAYER_SHOOT_BLANK = f"The shell is {cText('blank', 'cyan')}."
LANG_PLAYER_SHOOT_LIVE = f"The shell is {cText('LIVE', 'red')}."
LANG_DEALER_SHOOT_BLANK = f"The shell is {cText('blank', 'cyan')}."
LANG_DEALER_SHOOT_LIVE = f"The shell is {cText('LIVE', 'red')}."
LANG_DAMAGE_DEALER_ATHEAD = f"{LANG_DEALER} loses "
LANG_DAMAGE_DEALER_ATTAIL = " health."
LANG_DAMAGE_PLAYER_ATHEAD = "You lose "
LANG_DAMAGE_PLAYER_ATTAIL = " health."

LANG_PLAYER_CONTINUE_ALIVE = "Double or nothing?"
LANG_PLAYER_CONTINUE_DEATH = "RETRY?"
LANG_PLAYER_CONTINUE_YES = "Yes"
LANG_PLAYER_CONTINUE_NO = "No"
LANG_PRIZE_CURRENT = "Current prize: ${prize:,}"
LANG_PRIZE_CASHOUT = "You walked away with ${prize:,}."
LANG_PRIZE_LOST = "You lost everything."

LANG_PLAYER_HANDCUFFS_FAIL_SKIPPED = (
    f"{LANG_DEALER} is already skipping a turn; {cText('Handcuffs', 'yellow')} stay in your bag."
)
LANG_PLAYER_HANDCUFFS_FAIL_IMMUNE = (
    f"{LANG_DEALER} was just cuffed and cannot be cuffed again yet; {cText('Handcuffs', 'yellow')} stay in your bag."
)

# ---- Tutorial (three stages) and normal mode ----
LANG_FREE_ROUND_TITLE = "ROUND {round}/{total}"
LANG_STAGE_TITLE = "STAGE {stage}/{total}"
LANG_ROUND_TITLE = "ROUND {round}/{total}"
LANG_ROUND_OVERFLOW_TITLE = "ROUND {round}"
LANG_NO_ITEMS_THIS_STAGE = "No items in this stage."
LANG_WIRE_CUT = "The cable above is cut..."
LANG_NO_HEAL = "The cable is cut; healing items no longer work."
LANG_DOCTOR_REVIVE = "...Lucky I found you. It is not too late to turn back."
LANG_DOCTOR_RETRY = "Back to the table. This stage starts over."
LANG_TRUE_DEATH = "Nobody can save you this time."
LANG_STAGE_CLEAR = " cleared this stage!"
LANG_ALL_CLEAR = "All three stages cleared. You leave with the money."
LANG_GOD_WAIVER = "You obtained a waiver covered in blood. Signed: ... ...GOD"

# ---- Original Story Mode lines (tutorial mode) ----
LANG_PLAYER_RAP_ATHEAD = f"You snatch the {LANG_DEALER}'s "
LANG_PLAYER_RAP_ATTAIL = "."

LANG_DEALER_INSERT_SHELLS = f"[{LANG_DEVIL}] I INSERT THE SHELLS IN AN UNKNOWN ORDER."
LANG_DEALER_HIDDEN_SEQUENCE = f"[{LANG_DEVIL}] THEY ENTER THE CHAMBER IN A HIDDEN SEQUENCE."

LANG_DEALER_STAGE2_INTRO = f"[{LANG_DEVIL}] LET'S MAKE THIS A LITTLE MORE INTERESTING ..."
LANG_DEALER_STAGE2_ITEMS = f"[{LANG_DEVIL}] MORE ITEMS BEFORE EVERY LOAD."

LANG_DEALER_FINAL_SHOWDOWN_1 = f"[{LANG_DEVIL}] LONG LAST, WE ARRIVE AT THE FINAL SHOWDOWN."
LANG_DEALER_FINAL_SHOWDOWN_2 = f"[{LANG_DEVIL}] NO MORE DEFIBRILLATORS. NO MORE BLOOD TRANSFUSIONS."
LANG_DEALER_FINAL_SHOWDOWN_3 = f"[{LANG_DEVIL}] NOW, ME AND YOU, WE ARE DANCING ON THE EDGE OF LIFE AND DEATH."
