import pytest

def test_fraud_duplicate_payment(client):
    # Register Alice & Bob
    client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "password": "alicepassword", "full_name": "Alice Cooper"}
    )
    client.post(
        "/api/v1/auth/register",
        json={"email": "bob@example.com", "password": "bobpassword", "full_name": "Bob Marley"}
    )
    
    # Login Alice
    login_alice = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "alicepassword"}
    )
    alice_token = login_alice.json()["access_token"]
    
    # Login Bob to find his account number
    login_bob = client.post(
        "/api/v1/auth/login",
        json={"email": "bob@example.com", "password": "bobpassword"}
    )
    bob_token = login_bob.json()["access_token"]
    bob_stats = client.get(
        "/api/v1/stats/dashboard",
        headers={"Authorization": f"Bearer {bob_token}"}
    )
    bob_account_num = bob_stats.json()["account_details"][0]["account_number"]
    
    # Alice transfers $100 to Bob
    first_resp = client.post(
        "/api/v1/payments/transfer",
        json={"receiver_account_number": bob_account_num, "amount": 100.0, "description": "Duplicate test"},
        headers={"Authorization": f"Bearer {alice_token}"}
    )
    assert first_resp.status_code == 200
    
    # Alice tries to transfer $100 to Bob again immediately (should be blocked as duplicate)
    duplicate_resp = client.post(
        "/api/v1/payments/transfer",
        json={"receiver_account_number": bob_account_num, "amount": 100.0, "description": "Duplicate test"},
        headers={"Authorization": f"Bearer {alice_token}"}
    )
    assert duplicate_resp.status_code == 400
    assert "Duplicate payment detected" in duplicate_resp.json()["detail"]

def test_fraud_transaction_velocity(client):
    # Register Alice & Bob
    client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "password": "alicepassword", "full_name": "Alice Cooper"}
    )
    client.post(
        "/api/v1/auth/register",
        json={"email": "bob@example.com", "password": "bobpassword", "full_name": "Bob Marley"}
    )
    
    # Login Alice & Bob
    alice_token = client.post("/api/v1/auth/login", json={"email": "alice@example.com", "password": "alicepassword"}).json()["access_token"]
    bob_token = client.post("/api/v1/auth/login", json={"email": "bob@example.com", "password": "bobpassword"}).json()["access_token"]
    bob_account_num = client.get("/api/v1/stats/dashboard", headers={"Authorization": f"Bearer {bob_token}"}).json()["account_details"][0]["account_number"]
    
    # Deposit more money to Alice so she can afford 6 transfers of different amounts (to avoid duplicate checks)
    client.post(
        "/api/v1/payments/deposit",
        json={"amount": 2000.0},
        headers={"Authorization": f"Bearer {alice_token}"}
    )
    
    # Make 5 successful transfers with different amounts
    for i in range(1, 6):
        resp = client.post(
            "/api/v1/payments/transfer",
            json={"receiver_account_number": bob_account_num, "amount": float(10 + i), "description": f"Velocity test {i}"},
            headers={"Authorization": f"Bearer {alice_token}"}
        )
        assert resp.status_code == 200
        
    # The 6th transfer should exceed the velocity limit (which is 5 transactions per window)
    velocity_exceeded_resp = client.post(
        "/api/v1/payments/transfer",
        json={"receiver_account_number": bob_account_num, "amount": 99.0, "description": "Velocity breach"},
        headers={"Authorization": f"Bearer {alice_token}"}
    )
    assert velocity_exceeded_resp.status_code == 400
    assert "velocity" in velocity_exceeded_resp.json()["detail"]

def test_fraud_large_transaction_alert(client):
    # Register Alice & Bob
    client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "password": "alicepassword", "full_name": "Alice Cooper"}
    )
    client.post(
        "/api/v1/auth/register",
        json={"email": "bob@example.com", "password": "bobpassword", "full_name": "Bob Marley"}
    )
    
    # Login Alice & Bob
    alice_token = client.post("/api/v1/auth/login", json={"email": "alice@example.com", "password": "alicepassword"}).json()["access_token"]
    bob_token = client.post("/api/v1/auth/login", json={"email": "bob@example.com", "password": "bobpassword"}).json()["access_token"]
    bob_account_num = client.get("/api/v1/stats/dashboard", headers={"Authorization": f"Bearer {bob_token}"}).json()["account_details"][0]["account_number"]
    
    # Alice deposits $20,000
    client.post(
        "/api/v1/payments/deposit",
        json={"amount": 20000.0},
        headers={"Authorization": f"Bearer {alice_token}"}
    )
    
    # Alice transfers $15,000 (exceeds the large transaction threshold of 10,000)
    # It should complete successfully but raise a warning and log a TRANSFER_SUSPICIOUS audit event
    large_transfer_resp = client.post(
        "/api/v1/payments/transfer",
        json={"receiver_account_number": bob_account_num, "amount": 15000.0, "description": "Large real-estate buy"},
        headers={"Authorization": f"Bearer {alice_token}"}
    )
    assert large_transfer_resp.status_code == 200
    
    # Fetch admin audit logs to verify TRANSFER_SUSPICIOUS audit event was logged
    audit_logs_resp = client.get(
        "/api/v1/admin/audit-logs?action=TRANSFER_SUSPICIOUS",
        headers={"Authorization": f"Bearer {alice_token}"}
    )
    assert audit_logs_resp.status_code == 200
    logs = audit_logs_resp.json()
    assert len(logs) > 0
    assert "exceeds large transaction limit" in logs[0]["details"]["warnings"][0]
