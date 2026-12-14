# Windows 定时任务配置说明

> 本文件只提供配置命令，不自动创建或修改系统计划任务。
> 知识库根目录：`F:\新嵩公司资料\新嵩公司文件\Xinsong_FileSort\个人知识库_新嵩贸易`

## 一、自动化1：每日提炼

- 程序：`python`
- 参数：`F:\新嵩公司资料\新嵩公司文件\Xinsong_FileSort\个人知识库_新嵩贸易\_scripts\auto1_extract.py`
- 建议频率：每周一至周五 21:00
- 任务名称：`XinsongKnowledge_Auto1_Daily`

管理员 PowerShell 执行：

```powershell
$action = New-ScheduledTaskAction -Execute "python" -Argument "`"F:\新嵩公司资料\新嵩公司文件\Xinsong_FileSort\个人知识库_新嵩贸易\_scripts\auto1_extract.py`""
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday -At 21:00
Register-ScheduledTask -TaskName "XinsongKnowledge_Auto1_Daily" -Action $action -Trigger $trigger -Description "新嵩个人知识库每日提炼"
```

## 二、自动化2：每周模板迭代

- 程序：`python`
- 参数：`F:\新嵩公司资料\新嵩公司文件\Xinsong_FileSort\个人知识库_新嵩贸易\_scripts\auto2_synthesize.py`
- 建议频率：每周日 22:00
- 任务名称：`XinsongKnowledge_Auto2_Weekly`

```powershell
$action = New-ScheduledTaskAction -Execute "python" -Argument "`"F:\新嵩公司资料\新嵩公司文件\Xinsong_FileSort\个人知识库_新嵩贸易\_scripts\auto2_synthesize.py`""
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At 22:00
Register-ScheduledTask -TaskName "XinsongKnowledge_Auto2_Weekly" -Action $action -Trigger $trigger -Description "新嵩个人知识库每周模板迭代"
```

## 三、运行后检查

1. 查看 `_scripts/daily_operation_log.md`。
2. 查看 `_scripts/processed.log` 与 `_scripts/auto2_processed.log`。
3. 查看 `_scripts/pending_transcribe.md` 是否有新增待处理项。
4. 02 新卡片必须保持「待复核」，03 新模板必须保持「待实战验证」。

## 四、注意

- 计划任务使用当前用户身份运行，确保该用户对 F 盘知识库有读写权限。
- 不自动删除 01 原始资料。
- 不自动把待复核内容标记为已复核。
