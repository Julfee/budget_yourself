# Budget Yourself

个人现金流曲线工作台。当前实现按 `docs/【方案】更新-基于react.md` 完成基础架构，并按 `docs/单页现金日历迭代方案.md` 收敛为 React + FastAPI + PostgreSQL 单页产品。

## 已实现范围

- 默认从今天展示未来 30 天余额折线，支持调整起始日期和 7 / 30 / 90 天切换
- 悬停查看当天详情，点击折线节点直接创建支出
- 顶部快捷创建收入、支出
- 同一个表单支持单次 / 每日 / 每周 / 每月
- 折线图展示预计日终余额和收支日期标记
- 周期项目和未来单次记录集中管理
- 多账户余额直接维护并参与预测
- 预测只计算明确录入的收支，不再展示资金缺口和风险提示

## 本地 PostgreSQL

默认数据库连接：

```text
postgresql+psycopg://postgres:123456@localhost:5432/budget_yourself
```

首次运行前创建数据库：

```powershell
createdb -U postgres budget_yourself
```

如果本机没有 `createdb`，也可以进入 `psql` 执行：

```sql
CREATE DATABASE budget_yourself;
```

## 启动后端

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
copy .env.example .env
uvicorn app.main:app --reload
```

后端启动后会自动建表并写入默认设置、默认账户和基础分类。也可以使用 Alembic：

```powershell
alembic upgrade head
```

API 文档：

```text
http://127.0.0.1:8000/docs
```

## 启动前端

```powershell
cd frontend
npm install
npm run dev
```

访问：

```text
http://127.0.0.1:5173
```

Vite 已把 `/api` 代理到 `http://127.0.0.1:8000`。

## 基础验证

后端领域测试：

```powershell
cd backend
pytest
```

前端构建：

```powershell
cd frontend
npm run build
```
