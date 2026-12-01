import asyncio

from aiohttp import ClientSession


async def request_service_factory_key(session: ClientSession):
    url = "https://192.168.4.1:8080/service/factory_key"
    data = """{"factory_key":"c9b2f35d6c8c4c4b6aa7b59f2957d9f8c4"}"""
    headers = {
        "accept": "application/json",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
        "connection": "keep-alive",
        "content-type": "application/json",
        "cookie": "access_token=eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhZG1pbiIsInVzZXJuYW1lIjoiYWRtaW4iLCJyZWZyZXNoIjoiZXlKaGJHY2lPaUpTVXpJMU5pSXNJblI1Y0NJNklrcFhWQ0o5LmV5SnpkV0lpT2lKaFpHMXBiaUlzSW5WelpYSnVZVzFsSWpvaVlXUnRhVzRpTENKeVpXWnlaWE5vSWpwMGNuVmxMQ0oxYm1seGRXVmZhV1FpT2lJMU5XVXlOR0ptWWkwMVpqaGtMVFJsWkRJdE9HRTRZaTB6WVdJNE9UYzRORE5sWVRjaUxDSmxlSEFpT2pFM09UWXhNamt6TlRJc0ltbGhkQ0k2TVRjNU5qQTBNamsxTW4wLlYyWXZKSG5OMEFvRUQ2bUNEd1VDRTlabFRwX21SR2FNU2ZqM204ZU9Xd3VBcmQ3MkFlaUt2ck53V000bGxGSENSN2VSS0c0YUlJcTFkeWlvbm8zT1BReFR5S1VNRmp3WXgwX1l5ellJUUFVbkotX01CSDdNdVZWemM2NW5DVm5raGR3UHpFS2wyZXpFUnRIcFhqaEIwaXM5cVViNlFyVW55ZWFySmJiVmtLY1U1TXVFYl8zZldzUElqZ3RIQldzT0VuTVljejV5cXhiUmNDOTJyX3g0Qnk0RlAzTTFhNjlRUzFFaGJtSTdlYnRfZzYxSDl1alhZX3luSm91a3lUQWdRXzA3VlRIZ3ZjZWF6UTgzWW1HODdLaEdRRW9pRVNVUWNQYmV1WThxbW5GbHdSMHFZZjhuX3BOYTJpVzFGaTF1YXRwMy00QWRreDUwN09UbkFuZGlVZyIsImV4cCI6MTc5NjA0NzYyNiwiaWF0IjoxNzk2MDQ0MDI2fQ.TkNSLTmcJr_Rn5cZiH3k-Ok5y_MU6zOBl5GGTOzzDkLnr1Q0541ArTFWJnk4f024y0ohfjEiBZ4kkHdCYl-84ZZTogoD1c0wMqjIQmYIyWQcLtIjQ1hmCQHEVMgYmxqSiXnOmgAn6ozYghIk9aOThmUGc2LylH6sPQqGwuDU8DN3pf4iwcfpsxIYg62GpwGX1MPh67xfPk8Rs_ZZrlzxQEroIECvdGs46rF9C1Zgm-ghg6vDm5vVlMIqV1zWwK3NN0K_mwBW8EAIGJpY0ew7oboN8nldm75jyPTV3iaKaZHmgg9dhaBP30aXkrw2LULo0DxKWECvO7ncJ0bST7loNA",
        "host": "192.168.4.1:8080",
        "origin": "https://192.168.4.1:8080",
        "referer": "https://192.168.4.1:8080/web-app/factory",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36",
        "x-requested-with": "XMLHttpRequest"
    }

    async with session.post(url=url, ssl=False, headers=headers, json=data, timeout=20) as response:
        print(await response.text())


async def request_service_factory_import(session: ClientSession):
    url = "https://192.168.4.1:8080/service/factory/import"
    data = """{"wan_settings":{"1":{"is_connection_static":false,"ip_address":"192.168.0.99","subnet_mask":"255.255.255.0","gateway":"192.168.0.1","primary_dns":"192.168.0.1","secondary_dns":""}},"dhcp_server_settings":{"is_enable":true,"ip_start":"192.168.4.100","ip_end":"192.168.4.250","lease_time":5,"gateway":"192.168.4.1","primary_dns":"1.1.1.1","secondary_dns":"1.1.1.1"},"services":{"netbird":{"enabled":true,"system":{"name":"NetBird","config_path":"netbird/config.json"},"ui_settings":{"setup_key":"","preshared_key":"","server_address":"https://api.netbird.io:443","mtu":1280}},"mavlink-router":{"enabled":true,"system":{"name":"Mavlink-router","config_path":"/etc/mavlink-router/main.conf"},"ui_settings":{"internal_listening_port":"14550","wan_destination_ip":"192.168.88.22","lan_destination_ip":"192.168.4.201","destination_port":"14550","uart_baudrate":921600,"general":{"ReportStats":false,"DebugLogLevel":"","DeDuplicationPeriod":0,"TcpServerPort":5760},"endpoints":[{"type":"uart","name":"uart","enabled":true,"can_be_deleted":false,"device":"/dev/ttyAMA2","baud":921600},{"type":"udp","name":"alpha","enabled":true,"can_be_deleted":true,"mode":"Server","address":"0.0.0.0","port":14550},{"type":"udp","name":"endpoint_2","enabled":true,"can_be_deleted":true,"mode":"Normal","address":"192.168.4.222","port":14550},{"type":"udp","name":"endpoint_3","enabled":true,"can_be_deleted":true,"mode":"Normal","address":"192.168.88.48","port":14550}]}},"duckdns":{"enabled":false,"system":{"name":"DuckDNS"},"ui_settings":{"domains":"","token":"","ipv4":"","ipv6":"","interval":300}},"hmarka":{"enabled":false,"system":{"name":"Hmarka","config_path":"/etc/platform-config/hmarka.ini","image_name":"","image_tag":""},"ui_settings":{}},"wireguard":{"enabled":false,"system":{"name":"WireGuard"},"ui_settings":{"mode":"server","private_key":"","public_key":"","listen_port":51820,"address":"10.0.0.1/24, fd00::1/64","dns":"1.1.1.1, 2606:4700:4700::1111","mtu":"1280","post_up":"iptables -A FORWARD -i %1 -j ACCEPT; iptables -A FORWARD -o wg0 -j ACCEPT; iptables -t nat -A POSTROUTING -o eth+ -j MASQUERADE","post_down":"iptables -D FORWARD -i %1 -j ACCEPT; iptables -D FORWARD -o wg0 -j ACCEPT; iptables -t nat -D POSTROUTING -o eth+ -j MASQUERADE","peers":[{"name":"","public_key":"","allowed_ips":"10.0.0.2/32, fd00::2/128","endpoint":"","persistent_keepalive":25}]}},"docker_manager":{"version":1,"apps":[]}},"lan_settings":{"gateway":"192.168.4.1","devices":[]},"qos_settings":{"is_enable":true,"rules":[]},"firewall":{"port_forwarding_settings":{"rules":[]}}}"""
    headers = {
        "accept": "application/json",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
        "connection": "keep-alive",
        "content-type": "application/json",
        "cookie": "access_token=eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhZG1pbiIsInVzZXJuYW1lIjoiYWRtaW4iLCJyZWZyZXNoIjoiZXlKaGJHY2lPaUpTVXpJMU5pSXNJblI1Y0NJNklrcFhWQ0o5LmV5SnpkV0lpT2lKaFpHMXBiaUlzSW5WelpYSnVZVzFsSWpvaVlXUnRhVzRpTENKeVpXWnlaWE5vSWpwMGNuVmxMQ0oxYm1seGRXVmZhV1FpT2lJMU5XVXlOR0ptWWkwMVpqaGtMVFJsWkRJdE9HRTRZaTB6WVdJNE9UYzRORE5sWVRjaUxDSmxlSEFpT2pFM09UWXhNamt6TlRJc0ltbGhkQ0k2TVRjNU5qQTBNamsxTW4wLlYyWXZKSG5OMEFvRUQ2bUNEd1VDRTlabFRwX21SR2FNU2ZqM204ZU9Xd3VBcmQ3MkFlaUt2ck53V000bGxGSENSN2VSS0c0YUlJcTFkeWlvbm8zT1BReFR5S1VNRmp3WXgwX1l5ellJUUFVbkotX01CSDdNdVZWemM2NW5DVm5raGR3UHpFS2wyZXpFUnRIcFhqaEIwaXM5cVViNlFyVW55ZWFySmJiVmtLY1U1TXVFYl8zZldzUElqZ3RIQldzT0VuTVljejV5cXhiUmNDOTJyX3g0Qnk0RlAzTTFhNjlRUzFFaGJtSTdlYnRfZzYxSDl1alhZX3luSm91a3lUQWdRXzA3VlRIZ3ZjZWF6UTgzWW1HODdLaEdRRW9pRVNVUWNQYmV1WThxbW5GbHdSMHFZZjhuX3BOYTJpVzFGaTF1YXRwMy00QWRreDUwN09UbkFuZGlVZyIsImV4cCI6MTc5NjA0NzMwNCwiaWF0IjoxNzk2MDQzNzA0fQ.BDuqbX_VLSXiyTlFqECgjL7HFwSNtRC75G7qUVh0IZ7_TpuPNj04nyH3sHonGtRrMy-ZKTMqyuZhXsZeHAk3DbmAWoLN_lCvN187Kea1FrG84wbWrQbPhjaLNrTi5KB1D-ZHTOUuDEOAQdHpKLs4ZvkWs1gM8XW8ahdjJ17B04FmGYALeifV4C9nW-bmQF8nK5aIMqCfjvAfPg1iCqMWgcd1Isd-0casjOLrCsjC5jR2JrZcEI6zrbHqA852p0Chv-BlGmRH_uYr0lCOqu96gd4ynNTKz3lDolZvO9VMB0e4SSNU5NaE9ZNQLOrQjYcHgmlwljr8qJ9cs6IoDetajg",
        "host": "192.168.4.1:8080",
        "origin": "https://192.168.4.1:8080",
        "referer": "https://192.168.4.1:8080/web-app/factory",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36",
        "x-requested-with": "XMLHttpRequest"
    }

    async with session.post(url=url, ssl=False, headers=headers, json=data, timeout=20) as response:
        print(await response.text())


async def main():
    async with ClientSession() as session:
        await request_service_factory_key(session=session)


if __name__ == "__main__":
    asyncio.run(main())
