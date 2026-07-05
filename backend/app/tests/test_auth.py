def test_register_user(client):
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "password": "alicepassword", "full_name": "Alice Cooper"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "alice@example.com"
    assert data["full_name"] == "Alice Cooper"
    assert "id" in data
    assert data["role"] == "admin"  # First registered user is automatically admin

def test_register_duplicate_email(client):
    # First registration
    client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "password": "alicepassword", "full_name": "Alice Cooper"}
    )
    # Duplicate email
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "password": "bobpassword", "full_name": "Bob Cooper"}
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "A user with this email address already exists"

def test_login_user(client):
    # Register
    client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "password": "alicepassword", "full_name": "Alice Cooper"}
    )
    # Login
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "alicepassword"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"

def test_login_user_incorrect_password(client):
    # Register
    client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "password": "alicepassword", "full_name": "Alice Cooper"}
    )
    # Login with wrong password
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "wrongpassword"}
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Incorrect email or password"

def test_get_me(client):
    # Register
    client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "password": "alicepassword", "full_name": "Alice Cooper"}
    )
    # Login to get token
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "alicepassword"}
    )
    token = login_resp.json()["access_token"]
    
    # Get profile
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "alice@example.com"
    assert data["role"] == "admin"
