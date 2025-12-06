"""
水军检测系统 - 简化版主程序
"""

import os
import time
from datetime import datetime
from database import db


def show_menu():
    """显示菜单"""
    print("\n" + "="*50)
    print("基于AI的水军评论检测与溯源系统")
    print("="*50)
    print("1. 连接数据库")
    print("2. 导入评论数据")
    print("3. 执行AI检测")
    print("4. 查找水军集群")
    print("5. 查看统计信息")
    print("6. 导出检测结果")
    print("7. 批量处理所有任务")
    print("8. 退出系统")
    print("="*50)


def connect_database():
    """连接数据库"""
    print("\n📊 正在连接数据库...")
    if db.connect():
        print("✅ 数据库连接成功！")
        
        # 测试基本查询
        try:
            result = db.execute_query("SELECT COUNT(*) as count FROM comments")
            print(f"📝 当前评论数量: {result[0]['count'] if result else 0}")
        except:
            print("⚠️ 无法查询评论表，可能需要初始化数据库")
    else:
        print("❌ 数据库连接失败，请检查配置")


def import_data():
    """导入评论数据"""
    print("\n📥 导入评论数据")
    
    # 检查CSV文件
    csv_file = input("请输入CSV文件路径（直接回车使用默认文件）: ").strip()
    if not csv_file:
        csv_file = "comments.csv"
    
    if not os.path.exists(csv_file):
        print(f"❌ 文件不存在: {csv_file}")
        print("请先准备CSV文件，格式如下：")
        print("content,user_id,source,likes,post_time")
        print("'这个产品很好用','user001','淘宝',10,'2024-01-01 10:00:00'")
        return
    
    count = db.import_comments_from_csv(csv_file)
    print(f"✅ 导入完成，共导入 {count} 条评论")


def run_ai_detection():
    """执行AI检测"""
    print("\n🤖 执行AI检测")
    
    # 获取未检测的评论
    sql = """
    SELECT c.id, c.content 
    FROM comments c
    LEFT JOIN ai_features af ON c.id = af.comment_id
    WHERE af.id IS NULL
    LIMIT 100
    """
    
    comments = db.execute_query(sql)
    
    if not comments:
        print("✅ 所有评论都已检测完毕")
        return
    
    print(f"🔍 发现 {len(comments)} 条未检测的评论")
    
    for comment in comments:
        content = comment['content']
        
        # 简化的AI检测逻辑（实际应该调用AI模型）
        ai_prob = simple_ai_detect(content)
        
        # 更新数据库
        db.update_ai_detection(comment['id'], ai_prob)
        
        print(f"  评论 {comment['id']}: AI概率={ai_prob:.2f}")
        
        # 避免太快
        time.sleep(0.01)
    
    print("✅ AI检测完成")


def simple_ai_detect(content: str) -> float:
    """简化的AI检测逻辑"""
    import random
    import re
    
    if not content or len(content) < 10:
        return 0.3
    
    # 基于规则的简单检测
    score = 0.0
    
    # 规则1：重复词多
    words = content.split()
    if len(words) > 0:
        unique_words = set(words)
        repetition = 1 - len(unique_words) / len(words)
        if repetition > 0.5:
            score += 0.4
    
    # 规则2：特殊格式
    patterns = [
        r'真的非常.*好',  # 真的非常好用
        r'强烈推荐.*购买',  # 强烈推荐购买
        r'.*超级.*好',  # 超级好用
        r'物美价廉.*推荐',  # 物美价廉，推荐
    ]
    
    for pattern in patterns:
        if re.search(pattern, content):
            score += 0.3
            break
    
    # 规则3：长度异常
    if len(content) < 20 or len(content) > 500:
        score += 0.2
    
    # 添加一些随机性（模拟模型不确定性）
    score += random.uniform(-0.1, 0.1)
    
    # 确保在0-1之间
    return min(max(score, 0.0), 1.0)


def find_clusters():
    """查找水军集群"""
    print("\n🔍 查找水军集群")
    
    clusters = db.find_spam_clusters()
    
    if clusters:
        print("\n发现以下疑似水军集群：")
        print("-"*60)
        for i, cluster in enumerate(clusters, 1):
            print(f"集群 {i}:")
            print(f"  IP地址: {cluster['common_ip']}")
            print(f"  用户数: {cluster['user_count']}")
            print(f"  评论数: {cluster['comment_count']}")
            print(f"  平均AI概率: {cluster['avg_ai_prob']:.2%}")
            print("-"*40)
    else:
        print("✅ 未发现明显的水军集群")


def show_statistics():
    """显示统计信息"""
    print("\n📊 系统统计信息")
    
    stats = db.get_dashboard_stats()
    
    if stats:
        print("-"*40)
        print(f"评论总数: {stats.get('total_comments', 0):,}")
        print(f"AI评论数: {stats.get('ai_comments', 0):,}")
        print(f"用户总数: {stats.get('total_users', 0):,}")
        print(f"水军集群: {stats.get('total_clusters', 0):,}")
        print(f"今日评论: {stats.get('today_comments', 0):,}")
        
        if stats['total_comments'] > 0:
            ai_ratio = stats['ai_comments'] / stats['total_comments']
            print(f"AI比例: {ai_ratio:.2%}")
    else:
        print("❌ 无法获取统计信息")


def export_results():
    """导出结果"""
    print("\n💾 导出检测结果")
    
    filename = input("请输入导出文件名（直接回车使用默认）: ").strip()
    if not filename:
        filename = f"detection_results_{datetime.now().strftime('%Y%m%d')}.csv"
    
    if not filename.endswith('.csv'):
        filename += '.csv'
    
    success = db.export_results(filename)
    if success:
        print(f"✅ 结果已导出到: {filename}")


def batch_process():
    """批量处理所有任务"""
    print("\n⚙️ 批量处理所有任务")
    print("="*40)
    
    steps = [
        ("连接数据库", connect_database),
        ("导入示例数据", lambda: db.import_comments_from_csv("comments.csv")),
        ("执行AI检测", run_ai_detection),
        ("查找水军集群", find_clusters),
        ("导出结果", lambda: db.export_results("batch_results.csv")),
    ]
    
    for i, (name, func) in enumerate(steps, 1):
        print(f"\n步骤 {i}/{len(steps)}: {name}")
        print("-"*30)
        
        try:
            func()
            print(f"✅ {name} 完成")
        except Exception as e:
            print(f"❌ {name} 失败: {e}")
        
        time.sleep(1)
    
    print("\n" + "="*40)
    print("✅ 批量处理完成！")
    show_statistics()


def main():
    """主函数"""
    print("🚀 水军评论检测系统启动...")
    
    # 检查数据库连接
    try:
        db.connect()
    except:
        print("⚠️ 首次运行可能需要先创建数据库")
        print("请先运行SQL脚本创建数据库和表")
    
    while True:
        show_menu()
        
        try:
            choice = input("\n请选择操作 (1-8): ").strip()
            
            if choice == '1':
                connect_database()
            elif choice == '2':
                import_data()
            elif choice == '3':
                run_ai_detection()
            elif choice == '4':
                find_clusters()
            elif choice == '5':
                show_statistics()
            elif choice == '6':
                export_results()
            elif choice == '7':
                batch_process()
            elif choice == '8':
                print("\n👋 感谢使用，再见！")
                db.close()
                break
            else:
                print("❌ 无效选择，请重新输入")
            
            input("\n按回车键继续...")
            
        except KeyboardInterrupt:
            print("\n\n👋 用户中断操作")
            db.close()
            break
        except Exception as e:
            print(f"❌ 发生错误: {e}")
            continue


if __name__ == "__main__":
    main()