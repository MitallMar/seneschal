using System;
using System.Drawing;
using System.Windows.Forms;

namespace Dolya.Lab
{
    internal partial class Window
    {
        PointF Logical(MouseEventArgs e) { return Ink.P(e.X/Pixel,e.Y/Pixel); }

        protected override void OnMouseDown(MouseEventArgs e)
        {
            base.OnMouseDown(e);
            pointer = Logical(e);
            if (Current == null) return;
            var hit = At(pointer);
            if (ExportMenu || Help)
            {
                if (hit != null && e.Button == MouseButtons.Left) hit.Run();
                else ExportMenu = Help = false;
                Invalidate(); return;
            }
            if (Busy && !View.Contains(pointer)) return;
            if (Editing && (hit == null || hit.Key != "seed"))
            {
                Editing = false;
                if (hit == null || (hit.Key != "repeat" && hit.Key != "apply"))
                    EntryText = Draft.Seed.ToString();
            }
            if (e.Button == MouseButtons.Left && hit != null && !Busy)
            {
                if (hit.Slide != null)
                {
                    drag = hit; Capture = true;
                    drag.Slide(pointer.X);
                }
                else hit.Run();
                Invalidate(); return;
            }
            if (!View.Contains(pointer)) return;
            if (Mini.Contains(pointer))
            {
                Capture = draggingMini = true; FromMini(pointer); return;
            }
            if (e.Button == MouseButtons.Right)
            {
                if (!Busy)
                {
                    int id = CellAt(pointer);
                    if (hit != null && hit.Key.StartsWith("mark")) id = Current.Marks[hit.Key[4]-'0'].Cell;
                    Measure(id,true);
                }
                return;
            }
            if (e.Button == MouseButtons.Left || e.Button == MouseButtons.Middle)
            {
                Capture = panning = true;
                moved = e.Button == MouseButtons.Middle;
                pressed = pointer; startCentre = Ink.P(CentreX,CentreY);
            }
        }

        protected override void OnMouseMove(MouseEventArgs e)
        {
            base.OnMouseMove(e);
            pointer = Logical(e);
            if (drag != null) { drag.Slide(pointer.X); return; }
            if (draggingMini) { FromMini(pointer); return; }
            if (panning)
            {
                float dx = pointer.X-pressed.X, dy = pointer.Y-pressed.Y;
                if (dx*dx + dy*dy > 16) moved = true;
                if (moved)
                {
                    CentreX = startCentre.X-dx/ScaleMap; CentreY = startCentre.Y-dy/ScaleMap;
                    Constrain(); Cursor = Cursors.SizeAll;
                }
            }
            else Cursor = At(pointer) != null || Mini.Contains(pointer) ? Cursors.Hand :
                View.Contains(pointer) && !ExportMenu && !Help ? Cursors.Cross : Cursors.Default;
            Invalidate();
        }

        protected override void OnMouseUp(MouseEventArgs e)
        {
            base.OnMouseUp(e);
            pointer = Logical(e);
            bool measure = panning && !moved && !Busy && e.Button == MouseButtons.Left && View.Contains(pointer);
            panning = draggingMini = false; drag = null; Capture = false;
            if (measure) Measure(CellAt(pointer),false);
            Invalidate();
        }

        protected override void OnMouseCaptureChanged(EventArgs e)
        {
            base.OnMouseCaptureChanged(e);
            if (!Capture) { drag = null; panning = draggingMini = false; }
        }

        protected override void OnMouseWheel(MouseEventArgs e)
        {
            base.OnMouseWheel(e);
            if (Current == null || ExportMenu || Help || drag != null) return;
            var p = Logical(e);
            if (View.Contains(p)) Magnify((float)Math.Pow(1.24,e.Delta/120.0),p.X,p.Y);
        }

        protected override bool ProcessCmdKey(ref Message msg, Keys keyData)
        {
            if (Shortcut(keyData)) { Invalidate(); return true; }
            return base.ProcessCmdKey(ref msg,keyData);
        }

        internal bool Shortcut(Keys key)
        {
            if (Busy) return false;
            if (key == Keys.Escape)
            {
                if (ExportMenu || Help) ExportMenu = Help = false;
                else if (Editing) { Editing = false; EntryText = Draft.Seed.ToString(); }
                else if (Custom != null || ShowBlock) ResetMeasure();
                else if (FormBorderStyle == FormBorderStyle.None) FitWindow();
                else Fit();
                return true;
            }
            if (key == Keys.F1) { Help = !Help; ExportMenu = false; return true; }
            if (ExportMenu || Help) return false;
            if (Editing)
            {
                if (key == Keys.Enter) Apply();
                else if (key == (Keys.Control | Keys.A)) replaceSeed = true;
                else if (key == (Keys.Control | Keys.C) && EntryText.Length != 0) Clipboard.SetText(EntryText);
                else if (key == (Keys.Control | Keys.V))
                {
                    int parsed;
                    if (int.TryParse(Clipboard.GetText(), out parsed))
                    { EntryText = parsed.ToString(); replaceSeed = false; }
                }
                else if (key == Keys.Back || key == Keys.Delete)
                {
                    EntryText = replaceSeed || key == Keys.Delete || EntryText.Length == 0 ? "" :
                        EntryText.Substring(0,EntryText.Length-1);
                    replaceSeed = false;
                }
                else
                {
                    int digit = key >= Keys.D0 && key <= Keys.D9 ? key-Keys.D0 :
                        key >= Keys.NumPad0 && key <= Keys.NumPad9 ? key-Keys.NumPad0 : -1;
                    if (digit >= 0 || key == Keys.OemMinus || key == Keys.Subtract)
                    {
                        if (replaceSeed) EntryText = "";
                        replaceSeed = false;
                        if (digit == -1 && EntryText.Length == 0) EntryText = "-";
                        else if (digit >= 0 && EntryText.Length < 11) EntryText += digit.ToString();
                    }
                }
                return true;
            }
            if (key == Keys.F11) { FitWindow(); return true; }
            if (key == (Keys.Control | Keys.O)) { OpenRecipe(); return true; }
            if (key == Keys.N || key == (Keys.Control | Keys.N)) { NewSeed(); return true; }
            if (Current == null) return false;
            switch (key)
            {
                case Keys.Enter: if (TabIndexNow == 1) Apply(); else StartEditing(); break;
                case Keys.Home: Fit(); break;
                case Keys.T: Tips = !Tips; break;
                case Keys.G: Grid = !Grid; break;
                case Keys.Oemplus: case Keys.Add: Magnify(1.25f,MidX,MidY); break;
                case Keys.OemMinus: case Keys.Subtract: Magnify(.8f,MidX,MidY); break;
                case Keys.D1: case Keys.D2: case Keys.D3: Pick(key-Keys.D1); break;
                case Keys.Left: CentreX -= 86/ScaleMap; Constrain(); break;
                case Keys.Right: CentreX += 86/ScaleMap; Constrain(); break;
                case Keys.Up: CentreY -= 86/ScaleMap; Constrain(); break;
                case Keys.Down: CentreY += 86/ScaleMap; Constrain(); break;
                default: return false;
            }
            return true;
        }
    }
}
