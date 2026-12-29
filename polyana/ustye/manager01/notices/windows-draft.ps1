# Windows PowerShell 5.1. Construct and inspect an unsent local notification.
$ErrorActionPreference = 'Stop'
$OutputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$text = python -I -B -X utf8 (Join-Path $PSScriptRoot 'example.py') --urgent-text
if ($LASTEXITCODE -ne 0 -or -not $text -or $text.Length -gt 120) { throw 'Invalid draft' }
$null = [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime]
$null = [Windows.UI.Notifications.ToastNotification, Windows.UI.Notifications, ContentType = WindowsRuntime]
$doc = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText01)
$null = $doc.GetElementsByTagName('text').Item(0).AppendChild($doc.CreateTextNode($text))
$draft = [Windows.UI.Notifications.ToastNotification]::new($doc)
$xml = [xml] $draft.Content.GetXml()
if ($xml.SelectSingleNode('//text').InnerText -cne $text -or $xml.SelectNodes('//actions|//image|//@launch').Count) {
    throw 'Unexpected content'
}
$draft.Content.GetXml()
