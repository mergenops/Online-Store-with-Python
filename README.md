# Online Store with Python

REST API of an online store: accounts, categories, products with stock, and a cart per user.
Built with [Flask](https://flask.palletsprojects.com), [flask-smorest](https://flask-smorest.readthedocs.io)
and MongoDB.

## Run

Requires Python 3.11 or newer and a MongoDB server (local or Atlas).

```sh
pip install -r requirements.txt
cp .env.example .env    # then set SECRET_KEY, and COOKIE_SECURE=false for local http
python main.py
```

The API starts on http://127.0.0.1:5000. Interactive documentation is on `/docs`.

| Setting | Default | Meaning |
|---|---|---|
| `SECRET_KEY` | none, required | Signs the session cookie, at least 32 characters |
| `MONGO_URI` | `mongodb://localhost:27017` | MongoDB address |
| `MONGO_DATABASE` | `online_store` | Database name |
| `COOKIE_SECURE` | `true` | Send the session cookie over HTTPS only |

### First admin

New accounts are always clients. Register a user, then give it the admin role from the command line:

```sh
flask --app main promote-admin <username>
```

## Endpoints

| Method and path | Who | What |
|---|---|---|
| `POST /register` | Everyone | Create a client account |
| `POST /login` | Everyone | Log in, sets the session cookie |
| `POST /logout` | Everyone | Log out |
| `PUT /users/{id}` | Admin | Activate or deactivate a user |
| `GET /categories`, `GET /categories/{id}` | Everyone | Read categories |
| `POST /categories`, `PUT` and `DELETE /categories/{id}` | Admin | Change categories |
| `GET /products`, `GET /products/category/{id}` | Everyone | Products for sale, paged |
| `POST /products`, `PUT` and `DELETE /products/{id}` | Admin | Change products |
| `GET /cart` | Logged in | Own cart with the current total |
| `POST /cart` | Logged in | Add a product |
| `PUT` and `DELETE /cart/items/{product_id}` | Logged in | Change the count, remove a product |
| `DELETE /cart` | Logged in | Empty the cart |

Lists accept `page` and `page_size` (at most 100). Adding a product whose name already exists
raises its stock and keeps its price; use `PUT` to change the price.

### Example

```sh
curl -c cookies.txt -H "Content-Type: application/json" \
  -d '{"username": "<username>", "password": "<password>"}' http://127.0.0.1:5000/login

curl -b cookies.txt -H "Content-Type: application/json" \
  -d '{"product_id": "<product id>", "count": 2}' http://127.0.0.1:5000/cart
```

### Errors

Every error has the same shape. Validation errors also list the fields in `errors`.

```json
{"detail": "There are not enough pieces in stock.", "code": "OUT_OF_STOCK"}
```

## Security

- Passwords are stored as salted hashes and never returned.
- The role and status of a new account cannot be set by the client.
- Role and status are read from the database on every request, so a deactivated user is locked out
  immediately.
- A cart always belongs to the logged-in user; there is no way to address another user's cart.

## Code

```
main.py                 entry point
online_store/
  settings.py           settings from environment variables
  database.py           connection, timeouts, unique indexes
  security.py           session and access checks
  errors.py             error types and the JSON error format
  users/ categories/ products/ carts/
    routes.py           HTTP layer
    service.py          business rules and queries
    schemas.py          request and response validation
```

## Tests

The tests use an in-memory database, so no MongoDB server is needed.

```sh
pip install -r requirements-dev.txt
pytest
```

## License

[MIT](LICENSE)
