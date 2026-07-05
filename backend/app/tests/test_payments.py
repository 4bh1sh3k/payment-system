from decimal import Decimal

def test_deposit_mock(client):
    # Register Admin first so Alice is standard user
    client.post(
        "/api/v1/auth/register",
        json={"email": "admin@example.com", "password": "adminpassword", "full_name": "Admin User"}
    )
    # Register Alice
    client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "password": "alicepassword", "full_name": "Alice Cooper"}
    )
    # Login
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "alicepassword"}
    )
    token = login_resp.json()["access_token"]
    
    # Deposit $500
    deposit_resp = client.post(
        "/api/v1/payments/deposit",
        json={"amount": 500.0, "description": "ACH deposit"},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert deposit_resp.status_code == 200
    txn = deposit_resp.json()
    assert txn["status"] == "COMPLETED"
    assert txn["amount"] == "500.0000"
    
    # Check stats for updated balance
    stats_resp = client.get(
        "/api/v1/stats/dashboard",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert stats_resp.json()["metrics"]["total_balance"] == 1500.0  # 1000 initial + 500 deposit

def test_withdrawal_mock(client):
    # Register Admin first so Alice is standard user
    client.post(
        "/api/v1/auth/register",
        json={"email": "admin@example.com", "password": "adminpassword", "full_name": "Admin User"}
    )
    # Register Alice
    client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "password": "alicepassword", "full_name": "Alice Cooper"}
    )
    # Login
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "alicepassword"}
    )
    token = login_resp.json()["access_token"]
    
    # Withdraw $200
    withdraw_resp = client.post(
        "/api/v1/payments/withdraw",
        json={"amount": 200.0, "description": "Bank transfer withdrawal"},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert withdraw_resp.status_code == 200
    txn = withdraw_resp.json()
    assert txn["status"] == "COMPLETED"
    
    # Check balance
    stats_resp = client.get(
        "/api/v1/stats/dashboard",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert stats_resp.json()["metrics"]["total_balance"] == 800.0  # 1000 initial - 200 withdrawal

def test_internal_transfer(client):
    # Register Admin first so Alice and Bob are standard users
    client.post(
        "/api/v1/auth/register",
        json={"email": "admin@example.com", "password": "adminpassword", "full_name": "Admin User"}
    )
    # Register Alice (User)
    client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "password": "alicepassword", "full_name": "Alice Cooper"}
    )
    # Register Bob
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
    
    # Alice transfers $300 to Bob
    transfer_resp = client.post(
        "/api/v1/payments/transfer",
        json={"receiver_account_number": bob_account_num, "amount": 300.0, "description": "Rent payment"},
        headers={"Authorization": f"Bearer {alice_token}"}
    )
    assert transfer_resp.status_code == 200
    txn = transfer_resp.json()
    assert txn["status"] == "COMPLETED"
    assert txn["amount"] == "300.0000"
    
    # Check Alice's balance
    alice_stats = client.get(
        "/api/v1/stats/dashboard",
        headers={"Authorization": f"Bearer {alice_token}"}
    )
    assert alice_stats.json()["metrics"]["total_balance"] == 700.0  # 1000 - 300
    
    # Check Bob's balance
    bob_stats = client.get(
        "/api/v1/stats/dashboard",
        headers={"Authorization": f"Bearer {bob_token}"}
    )
    assert bob_stats.json()["metrics"]["total_balance"] == 1300.0  # 1000 + 300

def test_transfer_insufficient_funds(client):
    # Register Admin first so Alice and Bob are standard users
    client.post(
        "/api/v1/auth/register",
        json={"email": "admin@example.com", "password": "adminpassword", "full_name": "Admin User"}
    )
    # Register Alice
    client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "password": "alicepassword", "full_name": "Alice Cooper"}
    )
    # Register Bob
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
    
    # Login Bob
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
    
    # Alice transfers $5000 to Bob (Should fail)
    transfer_resp = client.post(
        "/api/v1/payments/transfer",
        json={"receiver_account_number": bob_account_num, "amount": 5000.0},
        headers={"Authorization": f"Bearer {alice_token}"}
    )
    assert transfer_resp.status_code == 400
    assert transfer_resp.json()["detail"] == "Insufficient funds to complete this transfer"
