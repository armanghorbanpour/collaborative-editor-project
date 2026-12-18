<div align="center">

# Collaborative Code Editor

**A real-time collaborative coding workspace built with Django, MonacoEditor, and Yjs.**

Create shared rooms, invite collaborators, and edit project files together in the browser.

<br>

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![DjangoChannels](https://img.shields.io/badge/Django%20Channels-WebSockets-2E6F9E)](https://channels.readthedocs.io/)
[![Daphne](https://img.shields.io/badge/Daphne-ASGI-444444)](https://github.com/django/daphne)
[![JavaScript](https://img.shields.io/badge/JavaScript-ES6%2B-F7DF1E?logo=javascript&logoColor=black)](https://developer.mozilla.org/en-US/docs/Web/JavaScript)
[![HTML5](https://img.shields.io/badge/HTML5-E34F26?logo=html5&logoColor=white)](https://developer.mozilla.org/en-US/docs/Web/HTML)
[![CSS3](https://img.shields.io/badge/CSS3-1572B6?logo=css3&logoColor=white)](https://developer.mozilla.org/en-US/docs/Web/CSS)
[![MonacoEditor](https://img.shields.io/badge/Monaco%20Editor-Code%20Editor-007ACC)](https://microsoft.github.io/monaco-editor/)
[![Yjs](https://img.shields.io/badge/Yjs-CRDT%20Synchronization-8A2BE2)](https://yjs.dev/)

</div>

------------------------------------------------------------------------

## Overview

Collaborative Code Editor is a browser-based coding workspace that
allows multiple users to work in the same room and edit project files
together in real time.

The application combines **Monaco Editor** for the coding experience
with **Yjs** for collaborative document synchronization. Django handles
application logic and persistence, while Django Channels and WebSockets
provide real-time communication between connected users.

This project is a practical learning and portfolio project for exploring
real-time web applications, collaborative editing, WebSocket
communication, and browser-based code editors.

## Features

### Real-Time Collaborative Editing

-   Multiple authorized users can work in the same room.
-   Changes to an open file are synchronized between connected
    collaborators.
-   Yjs provides CRDT-based shared document state to help merge
    concurrent edits.

### Browser-Based Code Editor

-   Monaco Editor integration, using the editor technology behind Visual
    Studio Code.
-   Syntax-aware editing for supported languages.
-   Language selection is shared through collaborative room settings.

### Rooms and Access Management

-   Create and manage collaborative rooms.
-   Room owners can review incoming access requests.
-   Users can request access to a room.
-   Room owners can manage members, including removing members and
    managing blocked users.
-   Approved users can enter the room without manually repeating the
    join process.

### Multi-File Workspace

-   Work with multiple files inside a room.
-   Each project file has its own collaborative Yjs document state.
-   File content is persisted and can be loaded again when the workspace
    is reopened.

### Account and Workspace Management

-   User registration and authentication.
-   Dashboard for accessing rooms and managing workspaces.
-   Room membership and access are checked by the server.



### Online Code Execution

The editor can run the active file through a provider-based execution service. The initial provider is OnlineCompiler.io and all API requests are sent from Django; the API key is never exposed to the browser.

- Supported languages: JavaScript, Python, TypeScript, Java, C++, C#, Go, Rust, PHP, Ruby, SQL, and Bash.
- HTML, CSS, YAML, Markdown, and XML remain editable but are not executable through this provider.
- The active file is executed from its current Yjs document state, including edits that have not yet been saved to the database.
- Standard input, standard output, standard error, exit code, execution time, and memory usage are shown in the shared room output panel when the provider returns them.
- Execution status and results are broadcast to all connected room members through the existing Django Channels WebSocket connection.
- Only one execution can be active in a room at a time. The Run button is disabled for all connected room members until the request finishes.
- The provider interface is isolated from the editor and room logic so another provider can be added later.

Configure the provider in `.env`:

```env
EXECUTION_PROVIDER=onlinecompiler
ONLINECOMPILER_API_KEY=your-api-key
```

Get an API-type key from the OnlineCompiler API Keys page. Do not use a WebSocket key, and never commit `.env` or expose the key in frontend code. The integration uses the synchronous REST endpoint `POST https://api.onlinecompiler.io/api/run-code-sync/`.

The application does not impose its own execution time, memory, or run-count quotas for this external provider. Request validation follows the provider's documented request limits (100 KB of source code and 5 MB of standard input). The provider controls execution quotas and sandbox resources.

**Current single-process limitation:** the room execution lock is held in process memory, and the project still uses `InMemoryChannelLayer`. This matches the current local single-process setup and does not require Redis or Celery. Do not run multiple ASGI worker processes and expect a shared room lock or cross-process WebSocket broadcasts. A multi-process deployment will need a shared channel layer and shared atomic lock storage, such as Redis.

## Technology Stack

| Technology | Purpose |
|:---|:---|
| Python 3.12 | Main programming language |
| Django 5.2 | Backend web framework |
| PostgreSQL | Relational database |
| Django Channels | WebSocket integration and real-time communication |
| Daphne | ASGI server |
| Monaco Editor | Browser-based code editor |
| Yjs | CRDT-based collaborative state synchronization |
| y-monaco | Integration between Yjs and Monaco Editor |
| HTML5 | Web page structure |
| CSS3 | Styling and layout |
| JavaScript (ES6+) | Frontend logic and interactions |
| Node.js & npm | Managing and building frontend dependencies |

> Monaco Editor, Yjs, and y-monaco are served locally by the project.
> The setup process builds the required browser-side vendor assets; the
> application does not need to load these libraries from a public CDN.

## How Collaboration Works

1.  A user creates a room and becomes its owner.
2.  Other users request access to the room.
3.  The owner approves or rejects incoming requests.
4.  Authorized collaborators open a project file in the editor.
5.  The browser creates or joins the Yjs document associated with that
    file.
6.  Yjs updates are exchanged through a Django Channels WebSocket
    connection.
7.  The shared document state is persisted so file content can be
    restored later.

Each file uses a separate collaborative document, keeping edits to
different files isolated from one another.

## Getting Started

Follow these steps to run the project locally.

### Prerequisites

Install: - **Python 3.12** - **PostgreSQL** - **Node.js and npm** -
**Git**

Verify your installations:

``` bash
python --version
node --version
npm --version
git --version
```

On Windows, the Python launcher may be available as `py` instead of
`python`.

#### Optional: Using fnm on Windows

If you manage Node.js with [fnm](https://github.com/Schniz/fnm), initialize
it in PowerShell before running `npm` commands:

```powershell
fnm env --use-on-cd --shell powershell | Out-String | Invoke-Expression
```

This initializes fnm for the current PowerShell session. To avoid running
the command manually every time, add the same line to your PowerShell
profile. You can open the profile with:

```powershell
notepad $PROFILE
```

Save the line, close PowerShell, and open a new terminal. This step is
only required for users who use fnm; a standard Node.js installation
does not need it.

### 1. Clone the Repository

``` bash
git clone https://github.com/armanghorbanpour/collaborative-editor-project.git
cd collaborative-editor-project
```

### 2. Create and Activate a Virtual Environment

**Windows (PowerShell):**

``` powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use Command Prompt:

``` bat
.venv\Scripts\activate.bat
```

**Linux / macOS:**

``` bash
python3.12 -m venv .venv
source .venv/bin/activate
```

### 3. Install Python Dependencies

``` bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create your local environment file from the example:

**Windows:**

``` powershell
Copy-Item .env.example .env
```

**Linux / macOS:**

``` bash
cp .env.example .env
```

Open `.env` and configure the values required by `.env.example`,
especially the Django secret key, database connection settings, and
debug configuration.

Do not commit your real `.env` file or put production secrets in
`.env.example`.

### 5. Create a PostgreSQL Database

Make sure the PostgreSQL service is running. Create a database and a
database user for the project.

For example, using `psql`:

``` sql
CREATE DATABASE collaborative_editor;
CREATE USER collab_user WITH PASSWORD 'change_this_password';
GRANT ALL PRIVILEGES ON DATABASE collaborative_editor TO collab_user;
```

If explicit schema privileges are required by your PostgreSQL setup,
connect to the database and grant them:

``` sql
\connect collaborative_editor
GRANT ALL ON SCHEMA public TO collab_user;
```

Update the database values in `.env` to match the database name,
username, password, host, and port you configured.

### 6. Build the Local Browser Libraries

The project uses local browser-side builds of Monaco Editor, Yjs, and
y-monaco.

From the project root, run:

``` bash
npm install
npm run vendor
```

This generates the vendor assets used by the frontend. Run these
commands after cloning and whenever the vendor dependencies or build
configuration change.

### 7. Apply Database Migrations

``` bash
python manage.py migrate
```

### 8. Create an Administrator Account

``` bash
python manage.py createsuperuser
```

Follow the prompts to create your account.

### 9. Start the Development Server

``` bash
python manage.py runserver
```

Open the application:

``` text
http://127.0.0.1:8000/
```

Register an account or sign in, then create a room to start
collaborating.

## Testing Real-Time Collaboration

You can test the application locally with two separate browser sessions:

1.  Start the development server.
2.  Register or sign in with the first account.
3.  Create a room.
4.  Open a private/incognito window or a second browser.
5.  Sign in with another account.
6.  Request access to the room.
7.  Approve the request from the room owner's session.
8.  Open the same file in both sessions and edit it.

Changes should synchronize between connected collaborators.

## Project Structure

The main application areas are organized into Django apps with separate
responsibilities:

``` text
collaborative-editor-project/
│
├── accounts/              # User accounts and authentication
├── workspaces/            # Rooms, memberships, access requests, and files
├── collaboration/         # Django Channels consumers and WebSocket routing
├── editor/                # Editor-related views and templates
│
├── config/                # Django settings, URLs, and ASGI configuration
├── static/
│   ├── js/                # Frontend JavaScript
│   ├── css/               # Stylesheets
│   ├── src/               # Frontend vendor build entry points
│   └── vendor/            # Generated local browser libraries
│
├── templates/             # Django templates
├── manage.py
├── requirements.txt
├── package.json
├── package-lock.json
└── .env.example
```

Local-only directories such as `.venv/`, `node_modules/`, and
environment files are intentionally excluded from version control.

## Development Notes

-   **Run commands from the project root:** Use the directory containing
    `manage.py` and `package.json`.
-   **Activate the virtual environment:** Activate `.venv` before
    installing Python packages or running Django commands.
-   **Build local vendor assets:** If editor libraries are missing after
    cloning, run `npm install` and `npm run vendor`.
-   **Database configuration:** The PostgreSQL database must exist and
    `.env` must contain matching connection settings before migrations
    are run.
-   **Development server:** `runserver` is intended for local
    development, not production deployment.
-   **Production deployment:** A production setup needs appropriate ASGI
    deployment, secure environment configuration, and
    deployment-specific static-file handling. The in-memory Channels
    layer is suitable for local single-process development, not
    multi-process production use; a production-grade channel layer such
    as Redis should be configured for a multi-process deployment.

## Troubleshooting

  -----------------------------------------------------------------------
  Problem                             What to check
  ----------------------------------- -----------------------------------
  `npm` is not recognized             Install Node.js and reopen the
                                      terminal. If you use fnm, make
                                      sure it is initialized in your
                                      PowerShell session. Verify with
                                      `node --version` and
                                      `npm --version`.

  Database connection error           Confirm PostgreSQL is running and
                                      `.env` contains the correct
                                      database credentials and host/port.

  Missing editor assets               Run `npm install` and
                                      `npm run vendor` from the project
                                      root.

  WebSocket connection fails          Confirm the development server is
                                      running and room/file access
                                      permissions are valid.

  Python package import error         Activate `.venv` and run
                                      `pip install -r requirements.txt`
                                      again.
  -----------------------------------------------------------------------

## Contributing

Contributions, bug reports, and feature suggestions are welcome.

1.  Fork the repository.
2.  Create a feature branch.
3.  Make your changes and test them locally.
4.  Submit a pull request with a clear description of the changes.

## License

No license information is specified here. If you intend to distribute
the project as open source, add a `LICENSE` file and update this section
accordingly.

------------------------------------------------------------------------

<div align="center">

**Built with Python, Django, Monaco Editor, and Yjs.**

If you find this project useful, consider giving the repository a ⭐
</div>
