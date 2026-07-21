# Glossary — Technical Terms Explained in Plain English

> Every term you will encounter in this bootcamp, defined clearly. Bookmark this page. When you see a word you don't understand, look it up here before Googling — the definitions here are written in context of what you're building.

Terms are grouped by topic area. Each entry has: **definition**, **analogy**, and **where you'll see it**.

---

## Navigation

- [Web & Internet Terms](#web--internet-terms)
- [HTTP Terms](#http-terms)
- [Authentication & Security Terms](#authentication--security-terms)
- [Database Terms](#database-terms)
- [Python Terms](#python-terms)
- [FastAPI & API Framework Terms](#fastapi--api-framework-terms)
- [Architecture Terms](#architecture-terms)
- [Testing Terms](#testing-terms)
- [DevOps & Infrastructure Terms](#devops--infrastructure-terms)
- [Data Structure Terms](#data-structure-terms)

---

## Web & Internet Terms

**API (Application Programming Interface)**
A defined set of rules that allows one piece of software to talk to another. Think of it as a menu in a restaurant — the menu defines what you can order (what requests you can make) and what you'll get back (what responses to expect). The kitchen (server) might be complex, but you only interact with the menu.

**AJAX (Asynchronous JavaScript and XML)**
A technique for making HTTP requests from a web page without reloading the entire page. The name is historical — modern code uses JSON, not XML. When you type in a search box and suggestions appear without a page reload, that's AJAX.

**Browser**
A program that renders HTML/CSS/JavaScript into visual pages and makes HTTP requests on your behalf. Chrome, Firefox, Safari, Edge. From a backend perspective, the browser is the client.

**Cache**
A temporary storage location for data that's expensive to compute or retrieve. The word "cache" comes from French meaning "hidden place." When your browser caches a web page, it saves a copy so it doesn't have to download it again on your next visit. *See also: Redis, Cache-Control.*

**CDN (Content Delivery Network)**
A network of servers distributed around the world that serve static files (images, CSS, JS) from the server geographically closest to the user. Cloudflare, AWS CloudFront, Fastly are CDNs. Reduces latency for global users.

**Client**
Any program that makes requests to a server. A browser is a client. A mobile app is a client. Your Python script using the `requests` library is a client. The `curl` command is a client.

**Client-Server Architecture**
The model where clients make requests and servers respond. The client doesn't know how the server works internally (this separation is intentional). *Phase 0, Module 1.*

**Cookie**
A small piece of data that a server sends to the browser, and the browser automatically sends back with every subsequent request to that domain. Used for sessions, authentication, preferences. Can be HttpOnly (not accessible to JavaScript — safer) or SameSite (controls cross-site behaviour).

**CORS (Cross-Origin Resource Sharing)**
A browser security feature. By default, a web page at `frontend.com` cannot make requests to `api.backend.com` (a different "origin"). CORS is the mechanism by which the backend says "I allow requests from `frontend.com`." Without CORS configured, your frontend will get a browser error even if the API works fine in Postman. *Phase 0, Advanced.*

**DNS (Domain Name System)**
The phonebook of the internet. Translates human-readable domain names like `google.com` into IP addresses like `142.250.80.46`. When you type `google.com`, your computer asks a DNS server "what IP address is this?" before making the connection. *Phase 0, Easy.*

**Domain**
The human-readable address of a server. `google.com`, `api.yourapp.com`, `localhost`. Composed of: subdomain (api), domain (yourapp), TLD (com).

**Endpoint**
A specific URL on your API that handles a specific type of request. `POST /auth/login` is an endpoint. `GET /users/{id}` is an endpoint. The term is interchangeable with "route" in most contexts.

**Host**
The network location of a server. Can be an IP address (`192.168.1.1`) or a domain name (`api.example.com`). In the URL `https://api.example.com:8000/users`, the host is `api.example.com`.

**HTTP (HyperText Transfer Protocol)**
The protocol (language of communication) that clients and servers use to communicate on the web. Defines how requests are formatted, what methods exist (GET, POST, etc.), and how responses look. Stateless — each request is independent. *Phase 0, Module 1.*

**HTTPS**
HTTP with a TLS/SSL layer on top. All data is encrypted in transit. The `S` stands for Secure. In production, all APIs must use HTTPS. Never send passwords over HTTP. *Phase 0, Easy.*

**IP Address**
A unique numerical address for every device connected to a network. Like a postal address for computers. IPv4: `192.168.1.1` (four numbers 0-255). IPv6: `2001:0db8:85a3:0000:0000:8a2e:0370:7334` (much longer, more addresses). *Phase 0, Easy.*

**Latency**
The time it takes for a request to travel from client to server and back. Measured in milliseconds. High latency = slow app. Affected by network distance, server load, database queries, etc.

**localhost**
The computer you're currently sitting at. When you run FastAPI locally and visit `http://localhost:8000`, you're talking to your own machine. IP equivalent: `127.0.0.1`.

**Payload**
The data part of a request or response. In a `POST /users` request, the JSON body `{"name": "Alice", "email": "alice@example.com"}` is the payload.

**Port**
A number (0–65535) that identifies a specific process on a machine. Like an apartment number within a building. Common ports: 80 (HTTP), 443 (HTTPS), 5432 (PostgreSQL), 6379 (Redis), 8000 (FastAPI dev), 22 (SSH). *Phase 0, Easy.*

**Protocol**
A set of rules that defines how two parties communicate. HTTP, HTTPS, TCP, UDP, SMTP (email) are all protocols. Think of it as the agreed language two people use to talk.

**Proxy / Reverse Proxy**
A proxy sits in front of clients. A reverse proxy sits in front of servers. Nginx is a reverse proxy — it receives all incoming requests and forwards them to your FastAPI app. Benefits: SSL termination, load balancing, caching, rate limiting. *Phase 12.*

**Request**
A message from a client to a server asking for something. Contains: method, URL, headers, optional body. *Phase 0, Intermediate.*

**Response**
A message from a server back to the client. Contains: status code, headers, optional body. *Phase 0, Intermediate.*

**Server**
A computer (or process) that listens for and responds to requests from clients. Your FastAPI application running on a machine is a server.

**Session**
A way to maintain state between stateless HTTP requests. The server stores state (e.g., "user 123 is logged in") and gives the client a session ID (usually in a cookie) to reference it. *Contrast with JWT, which is stateless.*

**TLS/SSL (Transport Layer Security / Secure Sockets Layer)**
The encryption protocol that makes HTTPS work. SSL is the old name; TLS is modern but people still say SSL. Creates an encrypted tunnel between client and server so interceptors can't read the data. *Phase 0, Advanced.*

**URL (Uniform Resource Locator)**
The full address of a resource: `https://api.example.com:8000/users/123?format=json#section`. Parts: protocol (`https`), host (`api.example.com`), port (`8000`), path (`/users/123`), query string (`format=json`), fragment (`#section`).

**WebSocket**
A protocol that creates a persistent, two-way connection between client and server. Unlike HTTP (one request → one response), WebSockets allow the server to push data to the client at any time. Used for real-time chat, notifications, live dashboards. *Phase 13.*

---

## HTTP Terms

**Body (Request Body)**
The data payload sent with POST, PUT, PATCH requests. Usually JSON. FastAPI reads this automatically via Pydantic models.

**Content-Type**
An HTTP header that tells the receiver what format the body is in. `application/json` means JSON. `multipart/form-data` means file upload. `application/x-www-form-urlencoded` means HTML form data.

**Idempotent**
An operation is idempotent if doing it multiple times has the same effect as doing it once. `GET /users/123` is idempotent — calling it 10 times doesn't change anything. `DELETE /users/123` is idempotent — after the first call the user is gone; calling it again has no additional effect. `POST /users` is NOT idempotent — calling it 3 times creates 3 users. *Phase 3.*

**Method (HTTP Method)**
The verb of an HTTP request. Indicates the intended action: GET (read), POST (create), PUT (full update/replace), PATCH (partial update), DELETE (remove), OPTIONS (check CORS), HEAD (headers only, no body). *Phase 3.*

**Pagination**
Breaking a large list of results into smaller pages. `GET /users?page=2&limit=20` returns the second page of 20 users. Prevents returning 10,000 rows at once. *Phase 3, Intermediate.*

**Path Parameter**
A variable part of the URL path. In `/users/{user_id}`, the `{user_id}` is a path parameter. `GET /users/123` — here `123` is the value of the path parameter.

**Query Parameter**
Key-value pairs appended to the URL after `?`. In `/users?role=admin&active=true`, `role` and `active` are query parameters. Used for filtering, sorting, pagination.

**Rate Limiting**
Restricting how many requests a client can make in a time window. Example: 100 requests per minute per IP. Protects your API from abuse and overload. *Phase 13.*

**Safe Method**
An HTTP method that does not modify server state. GET, HEAD, OPTIONS are safe. POST, PUT, PATCH, DELETE are not safe. All safe methods are also idempotent.

**Status Code**
A 3-digit number in every HTTP response indicating the outcome. 200 = OK, 201 = Created, 400 = Bad Request, 401 = Unauthorized, 403 = Forbidden, 404 = Not Found, 500 = Internal Server Error. *Phase 3.*

---

## Authentication & Security Terms

**Access Token**
A short-lived token (usually 15 minutes) that a client presents to prove identity. Sent in the `Authorization: Bearer <token>` header. If it expires, the client uses the refresh token to get a new one. *Phase 6.*

**Authentication (AuthN)**
The process of verifying who you are. Checking your username and password. "Are you really Alice?" *Distinct from authorization.*

**Authorization (AuthZ)**
The process of deciding what you're allowed to do. "Alice is authenticated, but is she allowed to delete this user?" *Distinct from authentication.*

**bcrypt**
A password hashing algorithm designed to be slow on purpose. Slowness defeats brute-force attacks. Has a "cost factor" — you can increase the computational cost as hardware gets faster. *Phase 6.*

**Bearer Token**
A type of HTTP authentication where the client sends a token in the header: `Authorization: Bearer eyJhbGciOiJIUzI1NiJ9...`. The server validates the token to identify the user.

**Claims (JWT Claims)**
The data payload inside a JWT. Standard claims: `sub` (subject/user ID), `exp` (expiration), `iat` (issued at), `iss` (issuer), `aud` (audience). Custom claims: `role`, `permissions`, `tenant_id`. *Phase 6.*

**CSRF (Cross-Site Request Forgery)**
An attack where a malicious website tricks a logged-in user's browser into making a request to your API. The browser automatically includes cookies, so the request appears legitimate. Prevented by CSRF tokens or SameSite cookie attribute. *Phase 9.*

**Encryption**
Transforming data so only authorized parties can read it. **Reversible** — you can decrypt with the right key. Do not confuse with hashing. Use encryption for: data at rest (PII, payment info). *Phase 9.*

**Hash / Hashing**
A one-way function that converts any data into a fixed-size string. **Irreversible** — you cannot "unhash" a value. Used for passwords: store the hash, verify by hashing the input and comparing. SHA-256, bcrypt, argon2 are hash algorithms.

**HTTPS (see Web Terms)**

**Identity**
Who a user is. After authentication, you know the user's identity (user ID, email, etc.).

**JWT (JSON Web Token)**
A compact, URL-safe token format. Contains header (algorithm), payload (claims), and signature. The signature means the server can verify the token hasn't been tampered with — without a database lookup. Format: `xxxxx.yyyyy.zzzzz`. *Phase 6.*

**OAuth2**
An authorization framework (not authentication!) that lets users grant third-party applications limited access to their accounts without sharing passwords. "Login with Google" uses OAuth2. *Phase 6, Advanced.*

**OpenID Connect (OIDC)**
An identity layer built on top of OAuth2. Adds a standard way to get user profile information. Used for SSO (Single Sign-On). *Phase 6, Advanced.*

**Password Salt**
A random value added to a password before hashing to ensure two identical passwords produce different hashes. Defeats rainbow table attacks. bcrypt generates and stores the salt automatically.

**Permission**
A specific action on a specific resource. `(users, delete)`, `(reports, export)`, `(settings, manage)`. The building block of RBAC. *Phase 7.*

**Principal**
The entity (user, service, role) whose identity has been established. After authentication, the currently authenticated user is "the principal."

**RBAC (Role-Based Access Control)**
An authorization model where permissions are assigned to roles, and roles are assigned to users. Instead of saying "Alice can delete users", you say "Admins can delete users" and "Alice is an Admin." *Phase 7.*

**Refresh Token**
A long-lived token (days/weeks) used only to obtain a new access token. Stored in the database (can be revoked). Never used for API calls directly. *Phase 6.*

**Salt (see Password Salt)**

**SQL Injection**
An attack where malicious SQL is inserted into user input. If your code does `f"SELECT * FROM users WHERE email = '{user_input}'"` and someone enters `'; DROP TABLE users; --`, your table is gone. Prevented by parameterized queries (SQLAlchemy does this). *Phase 9.*

**SSO (Single Sign-On)**
A system where one login grants access to multiple applications. Login to Google once, then access Gmail, YouTube, Drive without logging in again. *Phase 6, Advanced.*

**XSS (Cross-Site Scripting)**
An attack where malicious JavaScript is injected into a webpage and executed in other users' browsers. Usually through user-submitted content. Prevented by output encoding. *Phase 9.*

---

## Database Terms

**ACID**
Four properties that guarantee reliable database transactions:
- **Atomicity**: A transaction either completes fully or not at all (no partial writes).
- **Consistency**: The database always moves from one valid state to another.
- **Isolation**: Concurrent transactions don't interfere with each other.
- **Durability**: Once a transaction is committed, it persists even through crashes.
*Phase 5, Intermediate.*

**Aggregate**
In Domain-Driven Design, a cluster of related entities treated as a single unit. The root entity (Aggregate Root) is the only entry point. An `Order` with `OrderItems` is a classic aggregate. *Phase 8.*

**Alembic**
A database migration tool for SQLAlchemy. Tracks changes to your database schema over time and applies them in order. Like Git, but for your database schema. *Phase 5.*

**Composite Index**
An index on multiple columns together. Useful for queries that filter on multiple columns. `CREATE INDEX idx_user_status ON users (tenant_id, is_active)`.

**Constraint**
A rule enforced at the database level. PRIMARY KEY, FOREIGN KEY, UNIQUE, NOT NULL, CHECK are constraints. The database refuses any operation that violates a constraint.

**CTE (Common Table Expression)**
A named temporary result set defined with `WITH`. Makes complex queries more readable. `WITH active_users AS (SELECT * FROM users WHERE is_active = true)`.

**Cursor Pagination**
A pagination method using an opaque cursor (pointer into the dataset) instead of an offset. More efficient for large datasets. The client gets a cursor with each page and sends it back to get the next page. *Phase 5, Advanced.*

**Denormalization**
Intentionally introducing redundancy into a database for performance. For example, storing `user_name` in the `orders` table even though it's already in `users`. Faster reads, but you must keep the data in sync. *Phase 5.*

**ER Diagram (Entity-Relationship Diagram)**
A visual diagram showing tables (entities), their columns (attributes), and the relationships between them (foreign keys). The architectural blueprint of a database.

**Foreign Key**
A column in one table that references the primary key of another table. Enforces referential integrity — you can't create a post with a non-existent `author_id`. *Phase 5.*

**Index**
A data structure that speeds up queries on a column. Like a book's index — instead of scanning every page, you look up the index. Trade-off: faster reads, slightly slower writes, uses disk space. *Phase 5.*

**JOIN**
An SQL operation that combines rows from two or more tables based on a related column. INNER JOIN returns only matching rows. LEFT JOIN returns all rows from the left table plus matches. *Phase 5.*

**Migration**
A tracked, versioned change to the database schema. Adding a column, creating a table, adding an index — these are migrations. Applied in order by tools like Alembic. *Phase 5.*

**N+1 Problem**
A database performance bug where you make 1 query to get N objects, then N more queries to get related data — total N+1 queries. Fixed by eager loading (JOIN or IN query). The most common ORM performance bug. *Phase 5, Advanced.*

**Normalization**
Organizing a database to reduce data redundancy. 1NF: no repeating groups. 2NF: no partial dependencies. 3NF: no transitive dependencies. The goal is a single source of truth for each piece of data. *Phase 5.*

**ORM (Object-Relational Mapper)**
A library that maps database tables to Python classes and rows to objects. SQLAlchemy is an ORM. Lets you write Python instead of SQL for most operations. *Phase 5.*

**Primary Key**
A column (or combination) that uniquely identifies each row in a table. No two rows can have the same primary key. Usually `id`. *Phase 5.*

**Query Plan / EXPLAIN ANALYZE**
A database's internal plan for executing a query. `EXPLAIN ANALYZE SELECT ...` shows what the database will do and how long each step takes. Used for optimization. *Phase 5, Intermediate.*

**Repository Pattern**
A design pattern that abstracts database access behind an interface. Your service layer calls `user_repository.find_by_email()` and doesn't know or care if the data comes from PostgreSQL, SQLite, or an in-memory dict. *Phase 5, Advanced.*

**SQLAlchemy**
The most popular Python ORM. Has two APIs: Core (SQL expression language) and ORM (model-based). Supports async via `asyncio`. *Phase 5.*

**Transaction**
A group of database operations treated as a single unit. Either all succeed (COMMIT) or all fail (ROLLBACK). Critical for data integrity. *Phase 5.*

**UUID (Universally Unique Identifier)**
A 128-bit identifier guaranteed to be unique across all computers and all time. Format: `550e8400-e29b-41d4-a716-446655440000`. Better than auto-increment integers for distributed systems and for security (don't expose row counts). *Phase 5.*

**View**
A saved SQL query stored as a virtual table. `CREATE VIEW active_users AS SELECT * FROM users WHERE is_active = true`. Simplifies complex queries; doesn't store actual data. *Phase 5.*

**Window Function**
An SQL function that operates over a "window" of rows related to the current row. `ROW_NUMBER() OVER (PARTITION BY department_id ORDER BY salary DESC)` assigns ranks within each department. *Phase 5, Intermediate.*

---

## Python Terms

**Async / Await**
Python keywords for writing concurrent code without multiple threads. `async def` defines a coroutine. `await` pauses the coroutine until the awaited operation completes, freeing the event loop to run other coroutines. *Phase 2, Advanced.*

**Callable**
Anything that can be called with `()`. Functions, classes, and objects with `__call__` are callable. `callable(obj)` returns True if it is.

**Class**
A blueprint for creating objects. Defines attributes (data) and methods (functions). `class User: ...`.

**Context Manager**
An object that sets up and tears down a resource using the `with` statement. `with open("file.txt") as f:` ensures the file is closed even if an exception occurs. Implemented with `__enter__` / `__exit__` or `@contextmanager`. *Phase 2, Intermediate.*

**Coroutine**
A function defined with `async def`. It doesn't run immediately when called — you get a coroutine object. Must be `await`-ed or run with `asyncio.run()` to actually execute.

**Decorator**
A function that wraps another function to add behavior. `@app.get("/")` is a FastAPI decorator that registers the function as a route handler. *Phase 2, Intermediate.*

**Dataclass**
A class automatically given `__init__`, `__repr__`, `__eq__` based on type-annotated fields. `@dataclass class User: id: int; name: str`. Like Pydantic but simpler and without validation. *Phase 2, Advanced.*

**Dict Comprehension**
A concise way to build a dictionary: `{k: v for k, v in items.items() if v is not None}`.

**Duck Typing**
"If it walks like a duck and quacks like a duck, it's a duck." Python doesn't require explicit type declarations. If an object has the right methods, it works — regardless of its class.

**Exception**
An object that represents an error. When raised, it propagates up the call stack until caught by a `try/except` block. If never caught, the program crashes with a traceback.

**Generator**
A function that produces values lazily using `yield`. Instead of returning a list all at once, it yields one value at a time. Memory efficient for large datasets. `def count_up(n): for i in range(n): yield i`.

**f-string**
A string literal with embedded expressions: `f"Hello, {name}!"`. The expressions are evaluated at runtime. Introduced in Python 3.6. Preferred over `.format()` for readability.

**Lambda**
An anonymous, single-expression function: `square = lambda x: x * x`. Used for short callback functions in `map()`, `sorted()`, etc.

**List Comprehension**
A concise way to build a list: `[x * 2 for x in range(10) if x % 2 == 0]`. Preferred over equivalent `for` loops for simple transformations.

**Module**
A Python file that can be imported. `import os` imports the `os` module. Every `.py` file is a module.

**Package**
A directory with an `__init__.py` file that can be imported as a module. `from app.services import user_service`.

**Protocol (typing)**
A way to define an interface without inheritance. `class Sendable(Protocol): def send(self, message: str) -> None: ...`. Any class with a `send` method satisfies this protocol — structural typing. *Phase 2, Advanced.*

**Traceback**
The error report Python prints when an exception isn't caught. Read from the bottom up — the last line shows the exception type and message; the lines above show where in the code the error occurred. *See also: debugging-guide.md.*

**Type Hint**
A notation added to variables and function signatures to indicate expected types: `def add(a: int, b: int) -> int:`. Not enforced by Python at runtime but used by IDEs (VS Code) and type checkers (mypy) to catch bugs. *Phase 2, Advanced.*

**Virtual Environment (venv)**
An isolated Python installation for a project. Prevents dependency conflicts between projects. `python -m venv venv` creates one; `.\venv\Scripts\activate` activates it.

**Yield**
A keyword used in generators to produce a value and suspend the function: `yield value`. The function resumes from where it left off on the next iteration.

---

## FastAPI & API Framework Terms

**ASGI (Asynchronous Server Gateway Interface)**
The standard interface between async Python web frameworks and web servers. FastAPI is ASGI. Uvicorn is the ASGI server that runs FastAPI. *Contrast with WSGI, used by Flask/Django.*

**Background Task**
A task that runs after the HTTP response has been sent. FastAPI's `BackgroundTasks` class. Used for sending emails, webhooks, and other operations that shouldn't delay the response.

**Dependency Injection (DI)**
A design pattern where components declare their dependencies and an external system provides them. FastAPI's `Depends()` is its DI system. Instead of creating a database session inside a function, you declare `db: AsyncSession = Depends(get_db)` and FastAPI creates and manages it. *Phase 4.*

**Endpoint (see Web Terms)**

**HTTPException**
FastAPI's built-in exception for returning HTTP error responses. `raise HTTPException(status_code=404, detail="User not found")`.

**Lifespan**
A FastAPI concept for code that runs at application startup and shutdown. Used to initialize database connections, Redis clients, and background workers. *Phase 4, Advanced.*

**Middleware**
Code that runs on every request and response. Like a pipeline: request → middleware → route handler → middleware → response. Used for logging, authentication, CORS, rate limiting. *Phase 4.*

**OpenAPI**
A standard specification for describing REST APIs. FastAPI automatically generates an OpenAPI spec from your routes. Viewable at `/docs` (Swagger UI) and `/redoc`.

**Pydantic**
A Python library for data validation using type annotations. FastAPI uses Pydantic for request validation and response serialization. If the request body doesn't match the schema, FastAPI returns 422 automatically. *Phase 4.*

**Request Validation**
The process of checking that an incoming request matches the expected format. FastAPI + Pydantic handles this automatically.

**Response Model**
A Pydantic model that defines what the response will look like. FastAPI will filter the output to only include fields in the response model, preventing accidental data leaks.

**Route / Router**
A route is a URL pattern + HTTP method + handler function. A router is a group of related routes. `APIRouter` in FastAPI. *Phase 4.*

**Schema**
In FastAPI context, a Pydantic model that defines the shape of request or response data. `UserCreate` (what we accept for creating a user), `UserResponse` (what we return).

**Status Code (see HTTP Terms)**

**Swagger UI**
An interactive API documentation UI automatically generated by FastAPI at `/docs`. Lets you make API calls directly from the browser.

**Uvicorn**
An ASGI server that runs FastAPI applications. Fast, production-ready. Start with: `uvicorn app.main:app --reload`. In production, pair with Gunicorn as process manager.

---

## Architecture Terms

**Abstract Class**
A class that cannot be instantiated directly — it only exists to be subclassed. In Python: `from abc import ABC, abstractmethod`. Defines the interface (what methods must exist) without providing the implementation.

**Adapter Pattern**
A design pattern that wraps an incompatible interface to make it compatible. Like a power adapter for different country outlets. In code: wrap a third-party library with your own interface so you can swap it out. *Phase 8.*

**Aggregate (see Database Terms)**

**Clean Architecture**
An architecture pattern by Robert C. Martin. Code is organized in concentric circles (Entities → Use Cases → Interface Adapters → Frameworks). The rule: dependencies only point inward. *Phase 8.*

**Cohesion**
How related the responsibilities of a module/class are. High cohesion = good. A class that only does one thing (User management) is more cohesive than one that does user management AND sends emails AND generates reports.

**Command Pattern**
A design pattern that encapsulates a request as an object. Useful for queuing operations, undo/redo, and audit logging. *Phase 8.*

**Coupling**
How much one component depends on the internals of another. Low coupling = good. If changing Class A requires changing Class B, they are tightly coupled.

**DDD (Domain-Driven Design)**
An approach to software development focused on the core business domain. Key concepts: Entities, Value Objects, Aggregates, Repositories, Domain Services. *Phase 8, Advanced.*

**DIP (Dependency Inversion Principle)**
The D in SOLID. High-level modules should not depend on low-level modules. Both should depend on abstractions (interfaces/protocols). *Phase 8.*

**Entity (DDD)**
An object defined by its identity, not its attributes. A User is an entity — even if you change their name, they're still the same user because their ID is the same. *Phase 8.*

**Factory Pattern**
A design pattern that creates objects without specifying the exact class. `NotificationFactory.create("email")` might return an `EmailNotifier`; `NotificationFactory.create("sms")` returns an `SMSNotifier`. *Phase 8.*

**Facade Pattern**
A design pattern that provides a simple interface to a complex subsystem. Your `PaymentService` might be a facade hiding the complexity of calling a payment gateway, creating an invoice, sending a receipt email. *Phase 8.*

**ISP (Interface Segregation Principle)**
The I in SOLID. Many specific interfaces are better than one general-purpose interface. Don't force users to implement methods they don't need. *Phase 8.*

**Layered Architecture**
Organizing code into distinct layers: Presentation (API routers) → Service (business logic) → Repository (data access) → Database. Each layer only communicates with the layer directly below it. *Phase 8.*

**LSP (Liskov Substitution Principle)**
The L in SOLID. Subclasses must be substitutable for their base class without breaking the program. If `Bird` has `fly()`, don't inherit `Penguin` from `Bird`. *Phase 8.*

**Microservices**
An architecture where a large application is broken into small, independently deployable services that communicate over a network (usually HTTP or messaging). Contrast with a monolith. *Phase 13.*

**Monolith**
A single-process application with all functionality in one codebase/deployable. Simpler to start, harder to scale specific components. Start here; break into microservices when justified.

**OCP (Open-Closed Principle)**
The O in SOLID. Code should be open for extension but closed for modification. Add new behaviour by adding new code, not by changing existing code. Use strategy pattern, polymorphism. *Phase 8.*

**Observer Pattern**
A design pattern where objects (observers) subscribe to events from a subject. When the subject changes, all observers are notified. Pub/Sub, event systems, Django signals are implementations. *Phase 8.*

**Repository Pattern (see Database Terms)**

**SOLID**
Five design principles for object-oriented design: Single Responsibility, Open-Closed, Liskov Substitution, Interface Segregation, Dependency Inversion. *Phase 8.*

**SRP (Single Responsibility Principle)**
The S in SOLID. A class should have only one reason to change. A `UserService` should handle users; it should not also send emails or manage files. *Phase 8.*

**Strategy Pattern**
A design pattern that defines a family of algorithms, encapsulates each, and makes them interchangeable. Example: `StorageService` with swappable strategies: `S3Storage`, `AzureBlobStorage`, `LocalStorage`. *Phase 8.*

**Unit of Work**
A design pattern that groups database operations into a single transaction. The unit commits everything at the end or rolls back everything if anything fails. *Phase 5, Advanced.*

**Value Object (DDD)**
An object defined by its attributes, not its identity. An `Email` value object — two emails with the same address are equal. Immutable. *Phase 8.*

---

## Testing Terms

**AAA Pattern (Arrange-Act-Assert)**
The standard structure for a test: Arrange (set up the data and context), Act (call the function under test), Assert (verify the result is correct).

**Coverage**
The percentage of your code that is exercised by tests. 80%+ is a common target. `pytest --cov=app` measures it. High coverage doesn't guarantee no bugs, but it gives confidence.

**End-to-End Test (E2E)**
A test that exercises the entire system from frontend to database. The most realistic but slowest and most brittle. *Phase 10.*

**Fixture**
In pytest, a reusable piece of test setup. `@pytest.fixture def db(): ...` — you declare `db` as a parameter in your test functions and pytest injects it. *Phase 10.*

**Integration Test**
A test that tests how multiple components work together — usually involves a real database, real HTTP calls (or at least a test client). Slower than unit tests but catches more realistic bugs. *Phase 10.*

**Mock / Mocking**
Replacing a real object (database, email service, external API) with a fake one in tests. `unittest.mock.patch`. Lets you test code in isolation. *Phase 10.*

**Parametrize**
A pytest feature for running the same test with multiple inputs. `@pytest.mark.parametrize("email", ["bad", "also-bad@", "good@example.com"])`. *Phase 10.*

**TDD (Test-Driven Development)**
Write the test first, then write the code to make it pass. Controversial but useful for clarifying requirements.

**Unit Test**
A test that tests a single, isolated piece of code (usually a function or method) with all dependencies mocked out. Fast, focused. *Phase 10.*

---

## DevOps & Infrastructure Terms

**CI/CD (Continuous Integration / Continuous Deployment)**
CI: automatically running tests on every code push. CD: automatically deploying passing code to production. GitHub Actions implements this. *Phase 12.*

**Container**
A lightweight, isolated environment that packages an application with all its dependencies. Runs consistently on any machine. Docker creates and runs containers.

**Docker**
The most popular containerization tool. `docker build` creates an image; `docker run` starts a container. *Phase 12.*

**Docker Compose**
A tool for running multi-container applications. `docker-compose.yml` defines all your services (app, database, cache) and how they connect. One command (`docker-compose up`) starts everything. *Phase 12.*

**Environment Variable**
A key-value pair set in the operating system environment. Used to pass configuration to applications without hardcoding it. `DATABASE_URL=postgresql://...`. Never commit secrets to Git — use environment variables instead.

**Gunicorn**
A production-grade process manager for Python ASGI/WSGI apps. Manages multiple worker processes. Pair with Uvicorn workers for FastAPI: `gunicorn -w 4 -k uvicorn.workers.UvicornWorker app.main:app`. *Phase 12.*

**Health Check**
An endpoint (`/health`) that returns whether the application is running and ready to serve traffic. Kubernetes and load balancers use this to know when to send traffic. *Phase 11.*

**Image (Docker Image)**
A read-only template with instructions for creating a container. Built from a Dockerfile. Like a class (vs a container, which is an instance).

**Kubernetes (K8s)**
An open-source system for automating deployment, scaling, and management of containerized applications. Beyond this bootcamp but good to know it exists.

**Metrics**
Numerical measurements about your system: request rate, error rate, database query time, memory usage. Collected by Prometheus. Visualised by Grafana. *Phase 11.*

**Nginx**
A high-performance web server and reverse proxy. In production: Nginx receives requests, handles SSL, and forwards to FastAPI/Gunicorn. *Phase 12.*

**Observability**
The ability to understand your system's internal state from its external outputs (logs, metrics, traces). The three pillars: Logs, Metrics, Traces. *Phase 11.*

**OpenTelemetry**
A vendor-neutral observability framework. Standardises how you instrument code for tracing, metrics, and logs. *Phase 11.*

**Prometheus**
An open-source monitoring system that scrapes metrics from your application's `/metrics` endpoint and stores them as time-series data. *Phase 11.*

**Redis**
An in-memory data store. Used as: cache (store expensive query results), session store, message broker (Celery), Pub/Sub (WebSocket scaling), rate limiting counter. *Phase 13.*

**Structured Logging**
Logging in a machine-parseable format (JSON) instead of plain text. Makes logs searchable and filterable. `{"timestamp": "...", "level": "INFO", "message": "User logged in", "user_id": "123"}`. *Phase 11.*

**Trace / Distributed Tracing**
Tracking a single request as it flows through multiple services. A trace contains spans (individual operations). Tools: Jaeger, Zipkin, OpenTelemetry. *Phase 11.*

**Uvicorn (see FastAPI Terms)**

**Volume (Docker)**
Persistent storage for containers. Container filesystems are temporary — data is lost when the container stops. Volumes persist data to the host machine. *Phase 12.*

---

## Data Structure Terms

**Binary Search Tree**
A tree where each node has at most two children, and left children are smaller than the node, right children are larger. Database B-tree indexes are based on this.

**Hash Map / Hash Table**
A data structure that maps keys to values with O(1) average lookup. Python's `dict` is a hash map. Redis is essentially a distributed hash map.

**Queue**
A FIFO (First In, First Out) data structure. Message queues (RabbitMQ, Redis Queue) work this way — the first task added is the first task processed. *Phase 13.*

**Stack**
A LIFO (Last In, First Out) data structure. Python's call stack is literally a stack — the last function called is the first to return.

---

*Last updated: Phase 15 Capstone. If you encounter a term not in this glossary, please add it.*
