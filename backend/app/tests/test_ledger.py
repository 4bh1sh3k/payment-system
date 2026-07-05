from app.models.account import Account

def test_ledger_integrity_check(client, db_session):
    # Register Alice (Admin/First user)
    client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "password": "alicepassword", "full_name": "Alice Cooper"}
    )
    
    # Login Alice
    login_alice = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "alicepassword"}
    )
    alice_token = login_alice.json()["access_token"]
    
    # Run ledger check when healthy
    ledger_check = client.get(
        "/api/v1/admin/ledger-check",
        headers={"Authorization": f"Bearer {alice_token}"}
    )
    assert ledger_check.status_code == 200
    report = ledger_check.json()
    assert report["is_healthy"] is True
    assert report["drifting_accounts_count"] == 0
    assert report["unbalanced_transactions_count"] == 0
    
    # Manually tamper with Alice's account balance directly in DB to create drift
    alice_account = db_session.query(Account).first()
    assert alice_account is not None
    alice_account.balance = 5000.0  # Drift of 4000.0 (stored 5000, computed 1000)
    db_session.commit()
    
    # Run ledger check again when unhealthy
    ledger_check_unhealthy = client.get(
        "/api/v1/admin/ledger-check",
        headers={"Authorization": f"Bearer {alice_token}"}
    )
    assert ledger_check_unhealthy.status_code == 200
    unhealthy_report = ledger_check_unhealthy.json()
    assert unhealthy_report["is_healthy"] is False
    assert unhealthy_report["drifting_accounts_count"] == 1
    assert unhealthy_report["drifts"][0]["account_number"] == alice_account.account_number
    assert float(unhealthy_report["drifts"][0]["drift"]) == 4000.0
