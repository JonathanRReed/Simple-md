param([string]$Note)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms,System.Drawing
$form = New-Object System.Windows.Forms.Form
$form.Text = 'Drop a local note'
$form.StartPosition = 'Manual'
$form.Location = New-Object Drawing.Point(10,10)
$form.Size = New-Object Drawing.Size(175,125)
$form.TopMost = $true
$form.Add_MouseDown({
    $data = New-Object Windows.Forms.DataObject
    $data.SetFileDropList([Collections.Specialized.StringCollection]@($Note))
    [void]$form.DoDragDrop($data,[Windows.Forms.DragDropEffects]::Copy)
    $form.Close()
})
[Windows.Forms.Application]::Run($form)
