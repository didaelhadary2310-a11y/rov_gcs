from admin_clinet import send_admin

print(send_admin("status"))
print(send_admin("restart_service bridge"))
print(send_admin("restart_service banana"))