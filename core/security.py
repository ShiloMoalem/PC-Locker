from core.config_manager import load_config


def verify_password(entered_password):
    config = load_config()

    correct_password = str(config["password"])

    return entered_password == correct_password