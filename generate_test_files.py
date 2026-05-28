import os
from pathlib import Path

def create_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"Created: {path}")

def generate_test_data():
    base_dir = Path("test-folders")
    
    # 1. AI & Machine Learning Research
    ai_dir = base_dir / "AI-Research"
    create_file(ai_dir / "LLM-Safety-Alignment.md", """# 大语言模型安全对齐技术综述
摘要：随着大语言模型（LLM）能力的增强，其安全性也日益受到关注。本文总结了当前主流的安全对齐技术，包括RLHF、DPO等。
关键词：安全对齐, RLHF, 伦理
内容：安全对齐旨在确保模型的输出符合人类价值。""")
    
    create_file(ai_dir / "Transformer-Architecture-Explained.txt", """Transformer 架构解析
Transformer 是一种基于注意力机制（Attention）的深度学习架构。
它舍弃了传统的 RNN 和 CNN，在自然语言处理领域取得了巨大成功。
核心组件包括：多头注意力、前馈网络、层归一化。""")

    create_file(ai_dir / "DeepSeek-V3-Overview.md", """# DeepSeek-V3 模型介绍
DeepSeek-V3 是最新的开源大语言模型，具有 671B 参数。
它采用了多头潜在注意力（MLA）和深度自适应混合专家（MoE）架构。""")

    # 2. Course Notes & Education
    course_dir = base_dir / "Course-Notes"
    create_file(course_dir / "CS101-Lecture-01-Introduction.txt", """Computer Science 101 - Lecture 01
Introduction to Algorithms and Data Structures.
Today we discussed big-O notation and basic sorting algorithms like bubble sort and quick sort.""")
    
    create_file(course_dir / "Math-Calculus-Homework-Week4.md", """# Calculus Homework - Week 4
Topic: Integration by parts and substitution.
Solve the following integrals:
1. ∫ x sin(x) dx
2. ∫ ln(x) dx""")

    # 3. Project X - Development
    project_dir = base_dir / "Project-X"
    create_file(project_dir / "README.md", """# Project X: Document Organizer
A tool for organizing office documents using LLM-driven semantic clustering.
Features:
- File scanning
- Intent-based clustering
- Visualization""")
    
    create_file(project_dir / "main.py", """import os
import sys

def main():
    print("Welcome to Project X")
    
if __name__ == "__main__":
    main()""")

    create_file(project_dir / "utils.py", """def helper():
    pass""")

    # 4. Personal & Travel
    personal_dir = base_dir / "Personal"
    create_file(personal_dir / "2024-Japan-Trip-Plan.md", """# 2024 日本旅行计划
时间：2024年10月
目的地：东京、京都、大阪
行程：
- 第一天：抵达东京，游览涩谷
- 第二天：秋叶原、上野公园""")

    create_file(personal_dir / "Grocery-Shopping-List.txt", """Milk
Eggs
Bread
Apples
Chicken breast""")

    # 5. Work & Business
    work_dir = base_dir / "Work"
    create_file(work_dir / "Meeting-Minutes-2024-05-20.md", """# 会议纪要 - 2024-05-20
参加人员：张三、李四、王五
议题：季度预算审批
结论：
1. 批准研发部 50w 预算。
2. 市场部预算需进一步审议。""")

    create_file(work_dir / "Budget-Proposal.txt", """2024 Quarter 3 Budget Proposal
Marketing: $20,000
Engineering: $50,000
Operations: $15,000
Total: $85,000""")

if __name__ == "__main__":
    generate_test_data()
