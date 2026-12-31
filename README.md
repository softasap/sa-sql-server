sa-sql-server
=============

[![CI](https://github.com/softasap/sa-sql-server/actions/workflows/ci.yml/badge.svg)](https://github.com/softasap/sa-sql-server/actions/workflows/ci.yml)

This role installs Microsoft SQL Server on Linux (current GA release line,
default **SQL Server 2025**; select 2022/2019 with `mssql_release`).
Then you can connect with `sqlcmd` to create your first database and run queries.

 Prerequisites

 You must have a supported machine with at least 2 GB of memory (SQL Server
 setup refuses less; 4 GB recommended). Additional MS requirements
 might be checked here: https://learn.microsoft.com/en-us/sql/linux/sql-server-linux-setup#system

 Supported platforms (upstream packages.microsoft.com matrix, probed 2026-12-30):

| platform | SQL Server 2025 (default) | SQL Server 2022 | SQL Server 2019 |
|---|---|---|---|
| Ubuntu 22.04 (jammy) | ✔ | ✔ | — |
| Ubuntu 24.04 (noble) | ✔ | — | — |
| EL 9 (RHEL/Rocky/Alma) | ✔ | ✔ | — |
| EL 8 | — | ✔ | ✔ |
| Ubuntu 20.04 (focal) | — | ✔ | ✔ |
| Debian (any) | — | — | — |
| Alpine | — | — | — |

 Debian and Alpine have no `mssql-server` repositories at all
 (`packages.microsoft.com/debian/13/` carries only the `prod` tools repo;
 there are no musl builds) — they were dropped from the role matrix with
 that evidence. SQL Server 2022 is NOT available for Ubuntu 24.04 (no noble
 suite). Remote access also requires opening the firewall for port 1433
 (the role does not touch the firewall).

Simple

```YAML
  roles:
    - {
        role: "sa-sql-server",
        # Password for the SA user (required)
        # !! CHANGE ME — never ship this published default to production
        mssql_sa_password: "YourStrong1Passw0rd",

        # Product ID of the version of SQL server you're installing
        # Must be evaluation, developer, express, web, standard, enterprise, or your 25 digit product key
        # Defaults to developer
        mssql_pid: developer
      }
```

Advanced:


```YAML
  roles:
  - {
      role: "sa-sql-server",
      # Password for the SA user (required)
      mssql_sa_password: "YourStrong1Passw0rd",

      # Product ID of the version of SQL server you're installing
      # Must be evaluation, developer, express, web, standard, enterprise, or your 25 digit product key
      # Defaults to developer
      mssql_pid: developer,

      # SQL Server release line from packages.microsoft.com:
      # "2025" (default), "2022", "2019" — see support table above
      mssql_release: "2025",

      # TCP port the instance listens on (role uses it for the liveness wait)
      mssql_port: 1433,

      # Install SQL Server Agent (recommended)
      option_sql_install_agent: true,

      # Install SQL Server Full Text Search (optional)
      option_sql_install_fulltext: false,

      # Create an additional user with sysadmin privileges (optional)
      option_sql_install_user: true,
      sql_install_user: user,
      sql_install_user_password: "YourStrong1Passw0rd"
    }
```

Role variables
--------------

| variable | default | purpose |
|---|---|---|
| `mssql_sa_password` | `YourStrong1Passw0rd` | SA password. **Change it.** Complexity rules apply (8+ chars, 3+ char classes). Handled with `no_log` everywhere. |
| `mssql_pid` | `developer` | Edition / product key, fed to `mssql-conf` setup via `MSSQL_PID` |
| `mssql_release` | `"2025"` | Release line selector → repo path `mssql-server-<release>`; the role asserts your (distro, release) combo is actually published upstream |
| `mssql_port` | `1433` | Port for the post-setup liveness wait |
| `option_sql_install_agent` | `true` | Installs `mssql-server-agent` **and enables it** (`mssql-conf set sqlagent.enabled true` — the legacy role installed the package but never enabled it). SQL Server 2025 bundles the Agent into `mssql-server` (no separate package exists in the 2025 repos), so on 2025 the flag is a no-op install and only the enablement knob applies |
| `option_sql_install_fulltext` | `false` | Installs `mssql-server-fts` |
| `option_sql_install_user`, `sql_install_user`, `sql_install_user_password` | `false`, `user`, … | Creates a login with `sysadmin` role on fresh setups |

Tools: the role installs `mssql-tools18` (current `sqlcmd`, at
`/opt/mssql-tools18/bin/sqlcmd`) plus the ODBC developer package, and wires
`/opt/mssql-tools18/bin` into `/etc/environment` PATH. `sqlcmd` 18 encrypts
by default; local SA connections pass `-C` (trust the instance self-signed
certificate) — role code and the molecule acceptance tests handle this.

Usage with ansible galaxy workflow
----------------------------------

If you installed the sa-sql-server  role using the command


`
   ansible-galaxy install softasap.sa-sql-server
`

the role will be available in the folder library/sa-sql-server

Please adjust the path accordingly.

```YAML

     - {
         role: "softasap.sa-sql-server"
       }

```

Testing
-------

Local (libvirt, KVM): `make molecule-libvirt` — matrix is ubuntu2204,
ubuntu2404 and rocky9 at 4096 MB (SQL Server needs 2 GB+). CI runs the
docker scenario (`geerlingguy/docker-ubuntu2404-ansible`) with the full
install + acceptance round-trip.

Molecule acceptance (GOLD) executes the database end-to-end on every
platform: SA-authenticated `sqlcmd` creates a database and table, writes a
unique marker, reads it back and asserts equality against the control-side
value, restarts the service and proves the marker survives. Installed
engine major must match the selected release line.

Standalone box example: see `box-example/` (`init_galaxy.sh` +
`provision_box.sh` driven by `REMOTE_HOST` env var).

Migration notes (2026-12-30 boilerplate upgrade)
------------------------------------------------

- Legacy pinned SQL Server 2017 via the `ubuntu/16.04/mssql-server` xenial
  repo (EOL suite) → now tracks the current GA line (2025) with a release
  selector (`mssql_release`), per the upstream version policy.
- `apt_key` + one-suite `apt_repository` → `deb822_repository` with both
  Microsoft signing keys (`microsoft.asc` + `microsoft-rolling.asc`; the
  mssql repos are currently signed with the legacy key, the rolling key
  future-proofs rotation). EL hosts get the official-shaped repo file.
- Legacy tools install had a `when: mssql_present os failed` typo — an
  undefined variable that made the condition always false, so
  `mssql-tools` were silently never installed. Tools are now installed
  unconditionally (`mssql-tools18`).
- Legacy SA-password probe (`sqlcmd -P <pw>` on every converge, password in
  the process list) → datadir presence check; password-bearing tasks run
  with `no_log`.
- Legacy installed the SQL Agent but never enabled it → `sqlagent.enabled`
  is now set idempotently.
- Travis CI (docker-on-travis matrix, ubuntu 16.04) → GitHub Actions CI +
  molecule (libvirt default scenario + docker scenario). Legacy
  `tests/Dockerfile.*` zoo, prudentia box bootstrap and python2 bootstrap
  scripts removed; `box-example/` is now env-driven python3.
- mssql containers are heavy: the docker scenario keeps ubuntu2404 only
  (no GA mssql suite exists for 26.04; rocky9 geerlingguy image has broken
  sudo/PAM in containers). Full docker test coverage documented in
  `molecule/docker/molecule.yml`.

Copyright and license
---------------------

Code licensed under the [BSD 3 clause] (https://opensource.org/licenses/BSD-3-Clause) or the [MIT License] (http://opensource.org/licenses/MIT).

Subscribe for roles updates at [FB] (https://www.facebook.com/SoftAsap/)

Join Gitter channel at [Gitter] (https://gitter.im/softasap/)
