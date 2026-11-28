#!/usr/bin/env python3
"""
AI实习投递自动化控制台
"""

import sys
from pathlib import Path


def show_menu():
    print("\n" + "=" * 50)
    print("   AI实习投递自动化系统 - 滕昌保")
    print("=" * 50)
    print("\n请选择功能：\n")
    print("  1. 生成定制化简历和邮件(针对Excel公司列表)")
    print("  2. 批量发送邮件(交互式)")
    print("  3. Boss直聘自动投递")
    print("  4. 拉勾网自动投递")
    print("  5. 更新投递追踪表")
    print("  6. 查看投递统计")
    print("  7. 更新回复状态")
    print("  8. 导出待投递公司列表")
    print("  0. 退出")
    print("\n" + "-" * 50)


def main():
    while True:
        show_menu()
        choice = input("\n请输入选项 (0-8): ").strip()

        if choice == '0':
            print("\n再见！祝投递顺利！")
            break

        elif choice == '1':
            print("\n正在生成定制化内容...")
            from main import AIRecruitmentAgent
            agent = AIRecruitmentAgent()
            agent.run()

        elif choice == '2':
            print("\n准备发送邮件...")
            confirm = input("确认要发送邮件吗？建议先用--dry-run预览 (y/n): ").strip().lower()
            if confirm == 'y':
                from send_emails import BatchEmailSender
                sender = BatchEmailSender()
                sender.send_all(dry_run=False)
            else:
                print("已取消")

        elif choice == '3':
            print("\n启动Boss直聘自动投递...")
            from web_auto_apply import BossZhipinAutoApply

            greeting = """您好，我对贵公司的{job_name}岗位非常感兴趣。

我是滕昌保，AI Agent开发工程师，有以下经历：
- 中国软件杯国家一等奖(队长)
- 科大讯飞实习 + 云梦智联AI工程师(在职)
- 《AI智能体核心技术剖析与实践》清华大学出版社核心编者
- 精通LangChain、LangGraph、CrewAI、RAG等技术

期待能进一步交流！"""

            cities_input = input("请输入城市代码(多个用逗号分隔，北京=101010100): ").strip()
            cities = cities_input.split(',') if cities_input else ["101010100"]

            max_jobs = int(input("最多投递多少个职位 (默认30): ").strip() or "30")

            bot = BossZhipinAutoApply()
            try:
                bot.auto_apply_batch(
                    keywords="AI Agent",
                    cities=cities,
                    max_jobs=max_jobs,
                    greeting_template=greeting
                )
            finally:
                bot.close()

        elif choice == '4':
            print("\n拉勾网自动投递功能开发中...")
            # from web_auto_apply import LagouAutoApply
            # bot = LagouAutoApply()
            # bot.login()
            # bot.close()

        elif choice == '5':
            print("\n更新投递追踪表...")
            from tracker import ApplicationTracker
            tracker = ApplicationTracker()
            tracker.import_generated_applications()

        elif choice == '6':
            print("\n生成统计报告...")
            from tracker import ApplicationTracker
            tracker = ApplicationTracker()
            tracker.generate_statistics()

        elif choice == '7':
            print("\n更新回复状态")
            from tracker import ApplicationTracker
            tracker = ApplicationTracker()

            company = input("公司名: ").strip()
            replied = input("是否收到回复? (y/n): ").strip().lower() == 'y'
            interview = input("是否收到面试邀请? (y/n): ").strip().lower() == 'y'
            notes = input("备注: ").strip()

            tracker.update_response(company, replied, interview, notes)

        elif choice == '8':
            print("\n导出待投递公司列表...")
            from tracker import ApplicationTracker
            tracker = ApplicationTracker()
            pending = tracker.export_pending_companies()
            print(f"\n待投递公司 ({len(pending)}个):")
            for company in pending:
                print(f"  - {company}")

        else:
            print("\n无效选项，请重新输入")

        input("\n按Enter继续...")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n程序已退出")
        sys.exit(0)
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
