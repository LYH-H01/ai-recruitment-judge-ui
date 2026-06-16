"""
测试 AI 任务流程：上传简历 → 触发分析 → 轮询结果。
运行方式: cd backend && source .venv/Scripts/activate && python test_ai_flow.py
"""
import asyncio, httpx

async def main():
    async with httpx.AsyncClient(base_url='http://localhost:8000/api/v1', timeout=120) as client:
        # 登录
        r = await client.post('/auth/login', json={'username': 'admin', 'password': 'admin123'})
        print(f'Login status: {r.status_code}, body: {r.text[:200]}')
        token = r.json()['access_token']
        headers = {'Authorization': f'Bearer {token}'}

        # 候选人 3（此前已存在）
        r = await client.get('/candidates/3', headers=headers)
        c = r.json()
        print(f'候选人: {c["name"]} (id={c["id"]})')

        # 上传测试简历
        content = "姓名: 测试候选人\n年龄: 28\n学历: 本科\n毕业院校: 天津科技大学\n工作经历: 5年大客户销售经验\n项目经验: 主导1.5亿智算中心项目\n技能: 大客户销售、方案汇报、招投标"
        r = await client.post(
            f'/candidates/3/resumes/upload',
            files={'file': ('test_resume.txt', content.encode('utf-8'), 'text/plain')},
            headers=headers,
        )
        resume_id = r.json()['id']
        print(f'上传简历: id={resume_id}')

        # 触发 AI 分析
        r = await client.post(f'/candidates/3/resumes/{resume_id}/analyze', json={}, headers=headers)
        task_id = r.json()['task_id']
        print(f'创建任务: id={task_id}')

        # 轮询结果
        for i in range(60):
            await asyncio.sleep(2)
            r = await client.get(f'/ai-tasks/{task_id}', headers=headers)
            t = r.json()
            print(f'  第{i+1}次轮询: status={t["status"]}', end='')
            if t.get('total_score') is not None:
                print(f', score={t["total_score"]}', end='')
            if t.get('error_message'):
                print(f', error={t["error_message"]}', end='')
            print()
            if t['status'] in ('success', 'failed'):
                break

        if t['status'] == 'success':
            print('\n✅ AI 分析成功完成！')
        elif t['status'] == 'failed':
            print(f'\n❌ 失败: {t.get("error_message", "未知错误")}')

if __name__ == '__main__':
    asyncio.run(main())
