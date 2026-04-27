from aiogram.fsm.state import State, StatesGroup

class Questionnaire(StatesGroup):
    waiting_for_experience = State()
    waiting_for_referral = State()

class ChangeFakeName(StatesGroup):
    waiting_for_new_name = State()

class RequestRequisites(StatesGroup):
    waiting_for_amount = State()

class SendCheck(StatesGroup):
    waiting_for_check_photo = State()
    waiting_for_check_details = State()

class RequestQRCode(StatesGroup):
    waiting_for_amount = State()