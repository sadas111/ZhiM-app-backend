-- zhiM MySQL seed data
-- Safe to run multiple times (uses INSERT IGNORE / idempotent patterns where needed).

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- 1) Default users
-- account: root
-- password: root123456
INSERT IGNORE INTO users (user_id, account, password_hash, name, stage, grade, `role`)
VALUES (
  'u_root_000000000000000000000000000000',
  'root',
  '$2b$12$o3FJnXWl8JfiY3Cm4IAD4.WLILXnI06cHQvu3wBIdcOChrCQ0N/Je',
  '管理员',
  '高中',
  '高一',
  'admin'
);

-- 2) Sample knowledge points (Math)
INSERT IGNORE INTO knowledge_points
  (kp_id, subject, stage, grade, chapter, section, title, importance, definition, key_points, pitfalls, examples, extensions)
VALUES
  (
    'MATH-HS1-CH1-SEC1-KP001',
    '数学','高中','高一','函数与导数','函数概念',
    '函数的概念与表示',
    3,
    '函数是从一个集合到另一个集合的映射关系：对定义域内每个自变量x，都有唯一的因变量y与之对应。',
    '1) 三要素：定义域、值域、对应关系\n2) 常见表示：解析式/图像/表格\n3) 单调性与奇偶性是高频性质',
    '1) “一一对应”常被误解：应是“每个x对应唯一y”，不要求不同x对应不同y\n2) 忽略定义域导致错误',
    JSON_OBJECT('q','判断 y=x^2 是否为函数？','a','是；每个x对应唯一y'),
    '后续会用到：复合函数、反函数、函数图像变换'
  ),
  (
    'MATH-HS1-CH1-SEC2-KP002',
    '数学','高中','高一','函数与导数','导数基础',
    '导数的定义与几何意义',
    4,
    '导数是函数在某点的瞬时变化率：f''(x0)=lim_{Δx→0}[f(x0+Δx)-f(x0)]/Δx。',
    '1) 几何意义：切线斜率\n2) 物理意义：瞬时速度\n3) 与单调性：f''>0增，f''<0减',
    '1) 极限过程写错\n2) 混淆平均变化率与瞬时变化率',
    JSON_OBJECT('tip','做题先写定义，再套基本导数公式，最后检查定义域'),
    '与函数单调性、极值最值紧密相关'
  );

-- 3) Sample knowledge edges (optional)
INSERT IGNORE INTO knowledge_edges (from_kp_id, to_kp_id, edge_type)
VALUES
  ('MATH-HS1-CH1-SEC1-KP001','MATH-HS1-CH1-SEC2-KP002','related');

-- 4) Sample questions (Math)
INSERT IGNORE INTO questions
  (q_id, subject, kp_id, difficulty, qtype, stem, options, answer, analysis, source)
VALUES
  (
    'Q-MATH-0001',
    '数学',
    'MATH-HS1-CH1-SEC2-KP002',
    2,
    'single',
    '已知 f(x)=x^2，求 f''(1)。',
    JSON_ARRAY(
      JSON_OBJECT('key','A','text','0'),
      JSON_OBJECT('key','B','text','1'),
      JSON_OBJECT('key','C','text','2'),
      JSON_OBJECT('key','D','text','4')
    ),
    'D',
    'f''(x)=2x，所以 f''(1)=2。',
    'seed'
  ),
  (
    'Q-MATH-0002',
    '数学',
    'MATH-HS1-CH1-SEC1-KP001',
    1,
    'single',
    '下列说法正确的是：对每个x，都有唯一y与之对应，称为函数。',
    JSON_ARRAY(
      JSON_OBJECT('key','A','text','必须不同x对应不同y'),
      JSON_OBJECT('key','B','text','只要每个x对应唯一y即可'),
      JSON_OBJECT('key','C','text','y必须大于0'),
      JSON_OBJECT('key','D','text','定义域必须是整数')
    ),
    'B',
    '函数要求“每个x对应唯一y”，不要求“一一对应”。',
    'seed'
  );

SET FOREIGN_KEY_CHECKS = 1;
