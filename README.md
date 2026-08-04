# 材料热物性数据库

这是一个基于 Python、Qt 和 MySQL 的材料热物性数据库桌面程序。界面支持维护材料基本信息，并按温度点录入密度、导热系数、比热容、热扩散率和线膨胀系数等数据。

## 功能

- 材料信息：名称、牌号、类别、供应商、备注
- 热物性数据：温度、密度、导热系数、比热容、热扩散率、线膨胀系数、来源
- 搜索：按名称、牌号、类别、供应商过滤材料
- 数据维护：新增、保存、删除材料；添加和删除温度点
- 数据库初始化：可从界面按钮执行，也可手动运行 `sql/schema.sql`

## 安装

```powershell
cd C:\Users\lenovo\Documents\2030项目\material_thermal_db
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 配置 MySQL

复制配置文件：

```powershell
Copy-Item config.example.ini config.ini
```

修改 `config.ini`：

```ini
[mysql]
host = 127.0.0.1
port = 3306
user = root
password = your_password
database = material_thermal_db
```

也可以用环境变量覆盖配置：

- `MYSQL_HOST`
- `MYSQL_PORT`
- `MYSQL_USER`
- `MYSQL_PASSWORD`
- `MYSQL_DATABASE`

## 初始化数据库

方式一：启动程序后点击“初始化数据库”。

方式二：在 MySQL 客户端中执行：

```sql
SOURCE C:/Users/lenovo/Documents/2030项目/material_thermal_db/sql/schema.sql;
```

## 运行

```powershell
python run.py
```

如果程序启动时报 MySQL 连接错误，请先确认 MySQL 服务已启动，账号密码正确，并且用户有创建数据库和表的权限。
