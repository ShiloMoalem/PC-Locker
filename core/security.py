from core.config_manager import load_config


def verify_password(entered_password):
    config = load_config()

    correct_password = config.get("password")
    if not isinstance(correct_password, str):
        return False

    return entered_password == correct_password