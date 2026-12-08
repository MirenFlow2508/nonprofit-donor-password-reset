from password_reset_service import client_from_environment, request_donor_reset


def main() -> None:
    email = input("Donor email: ").strip()
    receipt = request_donor_reset(client_from_environment(), email)
    print(f"Reset email queued for {receipt.email}; message_id={receipt.message_id}")


if __name__ == "__main__":
    main()

