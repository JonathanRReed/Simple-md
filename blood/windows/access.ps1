param([int64]$Handle)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$doc = [Windows.Automation.AutomationElement]::FromHandle([IntPtr]$Handle)
$focused = [Windows.Automation.AutomationElement]::FocusedElement
$all = $doc.FindAll([Windows.Automation.TreeScope]::Descendants,[Windows.Automation.Condition]::TrueCondition)
$nodes = @($doc) + @($all)
$names = foreach ($node in $nodes) {
    if ($node.Current.ProcessId -eq $doc.Current.ProcessId) {
        [PSCustomObject]@{
            role=$node.Current.ControlType.ProgrammaticName
            name=$node.Current.Name
            focus=$node.Current.HasKeyboardFocus
        }
    }
}
$words = ''
$pattern = $null
if ($doc.TryGetCurrentPattern([Windows.Automation.TextPattern]::Pattern,[ref]$pattern)) {
    $words = $pattern.DocumentRange.GetText(1024)
}
[PSCustomObject]@{nodes=@($names);text=$words;active=($focused.Current.ProcessId -eq $doc.Current.ProcessId)} | ConvertTo-Json -Compress -Depth 4
