import os

import testinfra.utils.ansible_runner

testinfra_hosts = testinfra.utils.ansible_runner.AnsibleRunner(
    os.environ['MOLECULE_INVENTORY_FILE']).get_hosts('all')


def test_hosts_file(host):
    f = host.file('/etc/hosts')

    assert f.exists
    assert f.user == 'root'
    assert f.group == 'root'


def test_mssql_server_installed(host):
    mssql = host.package('mssql-server')

    assert mssql.is_installed


def test_sqlcmd_present(host):
    sqlcmd = host.file('/opt/mssql-tools18/bin/sqlcmd')

    assert sqlcmd.exists
    assert sqlcmd.is_file


def test_mssql_tools_path_wired(host):
    env = host.file('/etc/environment')

    assert env.contains('/opt/mssql-tools18/bin')


def test_mssql_service_enabled(host):
    svc = host.service('mssql-server')

    assert svc.is_enabled
