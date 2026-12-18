using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Web.Script.Serialization;
using System.IO;

namespace Dolya.Lab
{
    internal static class AtlasWriter
    {
        static int[] Encode(byte[] data, int stride, int x, int y, int w, int h)
        {
            var runs = new List<int>();
            int prev = -1, count = 0;
            for (int v = y; v < y+h; ++v)
                for (int u = x; u < x+w; ++u)
                {
                    int next = data[v*stride+u];
                    if (next != prev && count > 0) { runs.Add(count); runs.Add(prev); count = 0; }
                    prev = next; ++count;
                }
            runs.Add(count); runs.Add(prev);
            return runs.ToArray();
        }

        static object Route(Path p) { return new { metres = p.Metres, cells = p.Cells }; }

        // Import a recipe, not supplied walkability or path claims. A saved crop also
        // identifies the full layer. Reject incompatible versions and changed seeds.
        public static Tuple<Map, Map> Replay(string file)
        {
            const int limit = 16000000;
            if (!file.EndsWith(".json",StringComparison.OrdinalIgnoreCase) || new FileInfo(file).Length > limit)
                throw new InvalidDataException("Выберите JSON лаборатории объёмом до 16 МБ");
            var json = new JavaScriptSerializer { MaxJsonLength = limit, RecursionLimit = 12 };
            Settings settings;
            DriftMode mode;
            int month;
            string expected;
            try
            {
                var doc = (Dictionary<string, object>)json.DeserializeObject(File.ReadAllText(file));
                if ((string)doc["schema"] != "dolya.layer/1" || (string)doc["version"] != Map.Version)
                    throw new InvalidDataException();
                var args = (Dictionary<string,object>)doc["config"];
                settings = json.ConvertToType<Settings>(args);
                foreach (var f in typeof(Settings).GetFields())
                    if (!args.ContainsKey(f.Name) || !(args[f.Name] is int)) throw new InvalidDataException();
                settings.Validate();
                mode = (DriftMode)Enum.Parse(typeof(DriftMode),(string)doc["mode"]);
                month = (int)doc["month"]; expected = (string)doc["map_id"];
                if (month < 0 || month > 12000 || !Enum.IsDefined(typeof(DriftMode),mode) ||
                    (month == 0) != (mode == DriftMode.Stable)) throw new InvalidDataException();
            }
            catch (Exception ex)
            {
                throw new InvalidDataException("Файл не содержит параметров яруса версии 0.1",ex);
            }
            var initial = Engine.Generate(settings);
            var current = Drift.At(initial,mode,month);
            if (current.Fingerprint() != expected)
                throw new InvalidDataException("Отпечаток яруса отличается. Текущая карта сохранена.");
            return Tuple.Create(initial,current);
        }

        public static void Save(Map m, string file, int cropCenter = -1)
        {
            // Each 500 m crop is indexed locally. Absolute origin and full extent
            // allow adjacent patches to be aligned without using floating-point keys.
            bool full = cropCenter < 0;
            int w = full ? m.W : 200, h = full ? m.H : 200;
            int x = full ? 0 : Math.Max(0,Math.Min(m.W-w,cropCenter%m.W-w/2));
            int y = full ? 0 : Math.Max(0,Math.Min(m.H-h,cropCenter/m.W-h/2));
            var marks = m.Marks.Select((a,index) => new {
                id = a.Id, name = a.Name, zone = index+1, radius = a.Radius,
                x = a.Cell%m.W-x, y = a.Cell/m.W-y
            }).ToArray();
            var pairs = m.Routes.Select((p,j) => new {
                target = m.Marks[j+1].Id, shortest = Route(p.Shortest), a = Route(p.A), b = Route(p.B),
                buffer_cells = p.BufferCells, far_percent = p.FarPercent,
                island_cell = p.IslandCell, island_radius = p.IslandRadius, enclosed = p.EnclosedCells
            }).ToArray();
            var doc = new {
                schema = "dolya.layer/1", version = Map.Version, full = full,
                map_id = m.Fingerprint(), config = m.Config, variant = m.Variant,
                mode = m.Mode.ToString(), month = m.Epoch, step_m = Map.Step,
                width = w, height = h, full_width = m.W, full_height = m.H, origin_cell = new[]{x,y},
                order = "east,south", materials = Enum.GetNames(typeof(Ground)),
                tiles = Encode(m.Tiles,m.W,x,y,w,h), fixed_zones = Encode(m.Fixed,m.W,x,y,w,h),
                landmarks = marks, routes = full ? pairs : null,
                blind_ends = full ? m.BlindEnds : null
            };
            var json = new JavaScriptSerializer { MaxJsonLength = 64000000 };
            File.WriteAllText(file,json.Serialize(doc),new UTF8Encoding(false));
        }
    }
}
