#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import pandas as pd
import sys

# 读取所有TSV文件
files = [
    'shanghai_shenzhen_ai_startups.tsv',
    'beijing_ai_startups.tsv',
    'small_ai_startups_100.tsv',
    'small_startups_other_cities.tsv'
]

all_companies = []

for file in files:
    try:
        df = pd.read_csv(file, sep='\t', encoding='utf-8')
        all_companies.append(df)
        print(f"已读取 {file}: {len(df)} 家公司")
    except Exception as e:
        print(f"读取失败 {file}: {e}")

# 合并所有数据
combined = pd.concat(all_companies, ignore_index=True)
print(f"\n合并前总数: {len(combined)} 家")

# 去重（基于公司名）
combined = combined.drop_duplicates(subset=['公司名'], keep='first')
print(f"去重后总数: {len(combined)} 家")

# 筛选：只保留有邮箱的公司（不包括"待查"）
# 排除特殊备注中包含"排除"或"已上市"的公司
filtered = combined[
    (combined['招聘邮箱'].notna()) &
    (combined['招聘邮箱'] != '待查') &
    (combined['招聘邮箱'] != '') &
    (~combined['特殊备注'].astype(str).str.contains('排除|已上市', na=False))
].copy()

print(f"筛选后（有明确邮箱）: {len(filtered)} 家")

# 计算优先级评分
def calculate_priority(row):
    score = 0

    # 有明确邮箱 +50分
    if pd.notna(row['招聘邮箱']) and row['招聘邮箱'] != '待查':
        score += 50

    # 人数规模评分（20-100人最优）
    人数 = str(row['人数规模'])
    if any(x in 人数 for x in ['20-', '30-', '40-', '50-']):
        score += 30
    elif '100-' in 人数 or '80-' in 人数 or '60-' in 人数:
        score += 20
    elif '150-' in 人数 or '200' in 人数:
        score += 10

    # 融资阶段评分
    融资 = str(row['融资阶段'])
    if '天使' in 融资 or 'Pre-A' in 融资:
        score += 25
    elif 'A轮' in 融资 or 'A+' in 融资:
        score += 20
    elif 'B轮' in 融资:
        score += 15

    # AI Agent相关业务 +20分
    业务 = str(row['业务描述'])
    if any(x in 业务 for x in ['Agent', 'agent', 'RPA', 'rpa']):
        score += 20

    # 城市权重
    城市 = str(row['城市'])
    if '北京' in 城市 or '深圳' in 城市:
        score += 10
    elif '上海' in 城市 or '杭州' in 城市:
        score += 8

    return score

filtered['优先级评分'] = filtered.apply(calculate_priority, axis=1)

# 按优先级排序
filtered = filtered.sort_values('优先级评分', ascending=False)

# 添加优先级标签
def get_priority_label(score):
    if score >= 80:
        return 'Tier 1'
    elif score >= 60:
        return 'Tier 2'
    else:
        return 'Tier 3'

filtered['优先级'] = filtered['优先级评分'].apply(get_priority_label)

# 重新排列列顺序
columns_order = ['优先级', '公司名', '城市', '业务描述', '招聘邮箱',
                 '官网', '融资阶段', '人数规模', '特殊备注', '优先级评分']
filtered = filtered[columns_order]

# 保存Excel
output_file = 'AI初创公司投递清单_最终版.xlsx'
filtered.to_excel(output_file, index=False, engine='openpyxl')

print(f"\n已生成Excel: {output_file}")
print(f"\n统计信息:")
tier1 = len(filtered[filtered['优先级评分'] >= 80])
tier2 = len(filtered[(filtered['优先级评分'] >= 60) & (filtered['优先级评分'] < 80)])
tier3 = len(filtered[filtered['优先级评分'] < 60])
print(f"  Tier 1: {tier1} 家")
print(f"  Tier 2: {tier2} 家")
print(f"  Tier 3: {tier3} 家")
print(f"\n城市分布:")
print(filtered['城市'].value_counts())

# 显示Top 20
print(f"\nTop 20 推荐公司:")
print(filtered.head(20)[['优先级', '公司名', '城市', '业务描述', '招聘邮箱']].to_string(index=False))
