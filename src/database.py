"""
简化的数据库操作 - 只包含核心功能
"""

import pyodbc
import pandas as pd
from typing import List, Dict, Any
import json
from datetime import datetime


class SimpleDatabase:
    """简化的数据库操作类"""
    
    def __init__(self):
        # 连接字符串 - 根据你的实际情况修改
        self.connection_string = (
            'DRIVER={ODBC Driver 17 for SQL Server};'
            'SERVER=localhost;'
            'DATABASE=WaterArmyDetection;'
            'UID=sa;'
            'PWD=1;'
            'TrustServerCertificate=yes;'
        )
        
    def connect(self):
        """连接数据库"""
        try:
            self.conn = pyodbc.connect(self.connection_string)
            self.cursor = self.conn.cursor()
            print("✅ 数据库连接成功")
            return True
        except Exception as e:
            print(f"❌ 连接失败: {e}")
            return False
    
    def close(self):
        """关闭连接"""
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()
        print("✅ 数据库连接已关闭")
    
    def execute_query(self, sql: str, params: tuple = None) -> List[Dict]:
        """执行查询语句"""
        try:
            if params:
                self.cursor.execute(sql, params)
            else:
                self.cursor.execute(sql)
            
            # 获取列名
            columns = [column[0] for column in self.cursor.description]
            
            # 获取数据
            results = []
            for row in self.cursor.fetchall():
                results.append(dict(zip(columns, row)))
            
            return results
        except Exception as e:
            print(f"❌ 查询失败: {e}")
            return []
    
    def execute_update(self, sql: str, params: tuple = None) -> int:
        """执行更新语句"""
        try:
            if params:
                self.cursor.execute(sql, params)
            else:
                self.cursor.execute(sql)
            self.conn.commit()
            return self.cursor.rowcount
        except Exception as e:
            self.conn.rollback()
            print(f"❌ 更新失败: {e}")
            return 0
    
    # ========== 核心业务方法 ==========
    
    def import_comments_from_csv(self, csv_file: str) -> int:
        """从CSV导入评论数据"""
        try:
            # 读取CSV文件
            df = pd.read_csv(csv_file)
            print(f"📥 读取到 {len(df)} 条数据")
            
            # 插入数据
            count = 0
            for _, row in df.iterrows():
                sql = """
                INSERT INTO comments (content, user_id, source, likes, post_time)
                VALUES (?, ?, ?, ?, ?)
                """
                
                # 处理时间格式
                post_time = row.get('post_time', datetime.now())
                if isinstance(post_time, str):
                    try:
                        post_time = datetime.strptime(post_time, '%Y-%m-%d %H:%M:%S')
                    except:
                        post_time = datetime.now()
                
                params = (
                    str(row.get('content', ''))[:500],  # 限制长度
                    str(row.get('user_id', 'anonymous')),
                    str(row.get('source', 'unknown')),
                    int(row.get('likes', 0)),
                    post_time
                )
                
                self.execute_update(sql, params)
                count += 1
            
            print(f"✅ 成功导入 {count} 条评论")
            return count
        except Exception as e:
            print(f"❌ 导入失败: {e}")
            return 0
    
    def update_ai_detection(self, comment_id: int, ai_prob: float):
        """更新AI检测结果"""
        try:
            # 更新AI特征表
            sql1 = """
            INSERT INTO ai_features (comment_id, ai_probability, detection_time)
            VALUES (?, ?, GETDATE())
            """
            self.execute_update(sql1, (comment_id, ai_prob))
            
            # 更新评论表的AI标记
            sql2 = """
            UPDATE comments 
            SET is_ai_label = CASE WHEN ? >= 0.7 THEN 1 ELSE 0 END
            WHERE id = ?
            """
            self.execute_update(sql2, (ai_prob, comment_id))
            
            print(f"✅ 更新评论 {comment_id} 的AI检测结果: {ai_prob}")
            return True
        except Exception as e:
            print(f"❌ 更新失败: {e}")
            return False
    
    def find_spam_clusters(self):
        """查找水军集群（简化版）"""
        try:
            # 基于用户IP和评论时间的聚类
            sql = """
            -- 找出在短时间内使用相同IP发布相似评论的用户
            SELECT 
                common_ip,
                COUNT(DISTINCT user_id) as user_count,
                COUNT(*) as comment_count,
                AVG(ai_probability) as avg_ai_prob
            FROM comments c
            LEFT JOIN ai_features af ON c.id = af.comment_id
            LEFT JOIN user_behavior ub ON c.user_id = ub.user_id
            WHERE ub.common_ip IS NOT NULL
            GROUP BY ub.common_ip
            HAVING COUNT(DISTINCT user_id) >= 3  -- 至少3个用户
                AND COUNT(*) >= 10  -- 至少10条评论
                AND AVG(ai_probability) >= 0.6  -- 平均AI概率较高
            ORDER BY user_count DESC
            """
            
            clusters = self.execute_query(sql)
            print(f"🔍 发现 {len(clusters)} 个疑似水军集群")
            
            # 保存到集群表
            for i, cluster in enumerate(clusters, 1):
                sql_insert = """
                INSERT INTO spam_clusters 
                (cluster_id, user_id, risk_level, cluster_size, detection_time)
                VALUES (?, ?, ?, ?, GETDATE())
                """
                
                # 这里简化处理，实际应该获取该IP下的所有用户
                self.execute_update(sql_insert, (
                    i,  # 集群ID
                    f"ip_group_{cluster['common_ip']}",  # 简化表示
                    '高' if cluster['avg_ai_prob'] > 0.8 else '中',
                    cluster['user_count']
                ))
            
            return clusters
        except Exception as e:
            print(f"❌ 查找集群失败: {e}")
            return []
    
    def get_dashboard_stats(self) -> Dict:
        """获取仪表盘统计"""
        try:
            stats = {}
            
            # 评论总数
            result = self.execute_query("SELECT COUNT(*) as total FROM comments")
            stats['total_comments'] = result[0]['total'] if result else 0
            
            # AI评论数
            result = self.execute_query("SELECT COUNT(*) as count FROM comments WHERE is_ai_label = 1")
            stats['ai_comments'] = result[0]['count'] if result else 0
            
            # 用户总数
            result = self.execute_query("SELECT COUNT(DISTINCT user_id) as count FROM comments")
            stats['total_users'] = result[0]['count'] if result else 0
            
            # 集群数
            result = self.execute_query("SELECT COUNT(DISTINCT cluster_id) as count FROM spam_clusters")
            stats['total_clusters'] = result[0]['count'] if result else 0
            
            # 今日评论
            result = self.execute_query("""
                SELECT COUNT(*) as count 
                FROM comments 
                WHERE CAST(post_time AS DATE) = CAST(GETDATE() AS DATE)
            """)
            stats['today_comments'] = result[0]['count'] if result else 0
            
            return stats
        except Exception as e:
            print(f"❌ 获取统计失败: {e}")
            return {}
    
    def export_results(self, output_file: str = 'results.csv'):
        """导出检测结果"""
        try:
            sql = """
            SELECT 
                c.id,
                c.content,
                c.user_id,
                c.post_time,
                c.source,
                c.likes,
                c.is_ai_label,
                af.ai_probability,
                sc.risk_level,
                sc.cluster_id
            FROM comments c
            LEFT JOIN ai_features af ON c.id = af.comment_id
            LEFT JOIN user_behavior ub ON c.user_id = ub.user_id
            LEFT JOIN spam_clusters sc ON c.user_id = sc.user_id
            ORDER BY c.post_time DESC
            """
            
            results = self.execute_query(sql)
            
            if results:
                df = pd.DataFrame(results)
                df.to_csv(output_file, index=False, encoding='utf-8-sig')
                print(f"💾 结果已导出到 {output_file}，共 {len(df)} 条记录")
                return True
            else:
                print("⚠️ 没有数据可导出")
                return False
        except Exception as e:
            print(f"❌ 导出失败: {e}")
            return False


# 全局数据库实例
db = SimpleDatabase()