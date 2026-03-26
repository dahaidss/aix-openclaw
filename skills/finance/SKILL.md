# finance - 财经信息查询工具

通过Tushare接口查询LOF基金溢价率、净值、期货数据等。

## 功能

1. **白银LOF溢价率计算** - 计算国投白银LOF (161226) 的实时溢价率
2. **基金净值查询** - 获取任意基金的T-1净值
3. **场内价格查询** - 获取LOF基金的实时交易价格
4. **期货数据** - 沪银2606的昨日结算价和涨跌幅

## 【重要】2026-03-24 校验记录

1. **期货代码**: 必须用 `AG2606.SHF` (沪银2606)，不是 `AG.SHF`!
2. **昨日结算**: 必须用 `pre_settle` 字段，不是 `pre_close`!
3. **涨幅**: 用 (high+low)/2
4. **溢价率**: (场内价格 - T日估值) / T日估值 × 100%

## 计算公式

```
涨幅 = ((high+low)/2 - 昨日结算) / 昨日结算 × 100%
T日估值 = T-1净值 × (1 + 涨幅/100)
溢价率 = (场内价格 - T日估值) / T日估值 × 100%
```

## 使用方法

### 命令行运行

```bash
python3 ~/.openclaw/workspace/skills/finance/scripts/lof_premium_final.py [日期]
```

示例:
```bash
# 计算今天溢价率
python3 ~/.openclaw/workspace/skills/finance/scripts/lof_premium_final.py

# 计算指定日期溢价率
python3 ~/.openclaw/workspace/skills/finance/scripts/lof_premium_final.py 20260310
```

## 环境要求

- Python 3.7+
- tushare: `pip install tushare`
- TUSHARE_TOKEN 环境变量

## 注意事项

- 溢价率 = (场内价格 - 估值) / 估值 × 100%
- 正值表示溢价(场内>估值)，负值表示折价
- 数据来源: Tushare Pro (AG2606.SHF)
- 【关键】昨日结算用 pre_settle，不是 pre_close!
