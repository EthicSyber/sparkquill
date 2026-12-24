---
title: Automation with Ansible
group: Operations
summary: Inventory, playbook, task and module, the same result on every run, a dry run with check, the recap, and where passwords go.
decks: [network-operations]
labs: [ansible-network-settings]
tags: [device-management, cisco-ios, ansible, automation, yaml, ccna]
---
Every switch should get VLAN 20. With two switches you type it. With two hundred you make mistakes, and nobody knows which switches you forgot.

With a **configuration management** tool you write down how the devices should look, and the tool makes it so. **Ansible** is a popular one for networks because it is **agentless**: nothing is installed on the switches. It logs in over SSH, like you.

## The parts

| Part | What it is |
|---|---|
| **Control node** | the computer that runs Ansible, with Linux or macOS |
| **Inventory** | the list of devices, in groups |
| **Playbook** | what they should look like, in YAML |
| **Task** | one step in it |
| **Module** | the tool a task uses, such as `cisco.ios.ios_vlans` |

## The inventory

```ini
[access]
sw1 ansible_host=192.168.99.11
sw2 ansible_host=192.168.99.12

[access:vars]
ansible_connection=ansible.netcommon.network_cli
ansible_network_os=cisco.ios.ios
ansible_user=ansible
```

The group `access` has two switches. The lines under `[access:vars]` hold for both: connect with SSH, and expect Cisco IOS.

## The playbook

```yaml
- name: Set up the sales VLAN
  hosts: access
  gather_facts: false
  tasks:
    - name: VLAN 20 exists and has its name
      cisco.ios.ios_vlans:
        config:
          - vlan_id: 20
            name: SALES
        state: merged

    - name: Port 5 is an access port in VLAN 20
      cisco.ios.ios_config:
        parents: interface GigabitEthernet1/0/5
        lines:
          - description PRINTER
          - switchport access vlan 20
          - switchport mode access
        save_when: changed
```

- `hosts` says **where**, and `tasks` says **what**, from top to bottom.
- `parents` is the line you would type first, to get into the interface.
- `save_when: changed` copies the configuration to the startup-config if this task changed something. The default is never.

| Module | Does |
|---|---|
| `cisco.ios.ios_command` | runs show commands, changes nothing |
| `cisco.ios.ios_config` | makes sure that certain lines are there |
| `cisco.ios.ios_vlans` and others like it | manage one topic as data, not as lines |

For `ios_vlans`, **merged** adds to what is there. **overridden** makes the device match your list exactly, so it removes VLANs that you didn't write down. Know which one you use.

> [!PITFALL]
> YAML shows structure with **spaces**. One space too few changes the meaning, and tabs aren't allowed. Most first errors come from this.

## Run it

```bash
ansible-playbook -i inventory.ini vlan.yml --check --diff    # only say what would change
ansible-playbook -i inventory.ini vlan.yml                   # do it
```

sw1 already has the VLAN and the port. sw2 is new:

```text
TASK [VLAN 20 exists and has its name] *****************************************
ok: [sw1]
changed: [sw2]

TASK [Port 5 is an access port in VLAN 20] *************************************
ok: [sw1]
changed: [sw2]

PLAY RECAP *********************************************************************
sw1                        : ok=2    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
sw2                        : ok=2    changed=2    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

| Word | Meaning |
|---|---|
| `ok` | it was already right |
| `changed` | Ansible changed it, or would have, with `--check` |
| `failed` | the task ended with an error, and this device gets no more tasks |
| `unreachable` | Ansible couldn't connect |

In the recap, `ok` counts the changed tasks too.

> [!NOTE]
> For a switch or router with `network_cli`, a missing connection often shows as `failed` as well, with a message such as "Unable to connect to port 22". So read the message before you search the playbook for a mistake.

## The same result every time

Run it again, and both lines say `changed=0`. The task doesn't mean "type these commands". It means "it should look like this". If it does, nothing happens. This is called **idempotence**, and it is why you may run a playbook again without fear.

> [!TIP]
> Write commands in `ios_config` exactly as `show running-config` prints them. With `switchport acc vl 20`, Ansible doesn't find the line, types it again, and says `changed` every time.

If a later run says `changed` and you didn't change the playbook, someone changed the switch by hand. This is **configuration drift**.

## Passwords

Never write them into a playbook or an inventory. Put them in a file that **Ansible Vault** encrypts:

```bash
ansible-vault create group_vars/access/vault.yml
ansible-playbook -i inventory.ini vlan.yml --ask-vault-pass
```

Then the whole folder can go into Git, and you see who changed what, and when.

## Change two hundred switches safely

1. Look first, with `--check --diff`.
2. Try one switch: `--limit sw1`.
3. Then the group, in small portions. `serial: 10` in the playbook takes ten at a time.
4. Check the result with a show command, also through Ansible.

A mistake in a playbook is made two hundred times as well. That is why step 2 matters.

## Other tools

| Tool | Agent on the device | Style |
|---|---|---|
| **Ansible** | no | YAML, pushed from one computer |
| **Puppet**, **Chef** | usually yes | each device fetches its own settings |
| **Terraform** | no | describes cloud and other resources, and remembers what it made |

A controller, such as Cisco Catalyst Center, is another way to the same goal: you set a rule once, and it reaches all devices.

## Check yourself

:::answer The first task fails on sw7 with "Unable to connect to port 22". Is there an error in the playbook?
Probably not. Ansible never got to the switch. Check its address, SSH and the login.
:::

:::answer You run a playbook every night, and it always changed nothing. Today it says `changed=1` for one switch. What does that tell you?
Somebody changed that switch by hand, and Ansible has just set it back. Find out who, and why.
:::

:::answer What is the risk of `state: overridden` with a list that has only VLAN 20?
Ansible removes the other VLANs from the switch, because they aren't on the list.
:::
