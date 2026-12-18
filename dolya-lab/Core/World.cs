using System;
using System.Collections.Generic;

namespace Dolya.Lab
{
    // Geometry is independent of the window, player knowledge and simulation time.
    public enum Ground : byte { Rock, Floor, Water, Drop, Rift }
    public enum DriftMode { Stable, Local, Regional, Rebuild }

    public sealed class Settings
    {
        public int Seed = 1847;
        public int Size = 1;    // 0..2, all at the same spatial resolution
        public int Entrance;    // north, east, south, west
        public int Chambers = 50;
        public int Space = 52;
        public int Width = 44;
        public int Bend = 54;
        public int Loops = 48;
        public int Spurs = 65;
        public int Water = 55;
        public int Drops = 50;
        public int Rifts = 53;

        public Settings Copy() { return (Settings)MemberwiseClone(); }

        public void Validate()
        {
            if (Size < 0 || Size > 2 || Entrance < 0 || Entrance > 3)
                throw new ArgumentOutOfRangeException("Size/Entrance");
            foreach (int v in new[] { Chambers, Space, Width, Bend, Loops, Spurs, Water, Drops, Rifts })
                if (v < 0 || v > 100) throw new ArgumentOutOfRangeException("Geography");
        }
    }

    public struct Point2
    {
        public double X, Y;
        public Point2(double x, double y) { X = x; Y = y; }
        public static Point2 operator +(Point2 a, Point2 b) { return new Point2(a.X + b.X, a.Y + b.Y); }
        public static Point2 operator -(Point2 a, Point2 b) { return new Point2(a.X - b.X, a.Y - b.Y); }
        public static Point2 operator *(Point2 a, double v) { return new Point2(a.X * v, a.Y * v); }
        public Point2 Normal { get { return new Point2(-Y, X); } }
        public double Len2 { get { return X * X + Y * Y; } }
        public double Len { get { return Math.Sqrt(Len2); } }
        public static Point2 Polar(double angle) { return new Point2(Math.Cos(angle), Math.Sin(angle)); }
    }

    public sealed class Landmark
    {
        public readonly string Id, Name;
        public readonly int Cell, Radius;
        public Landmark(string id, string name, int cell, int radius)
        {
            Id = id; Name = name; Cell = cell; Radius = radius;
        }
    }

    public sealed class Path
    {
        public int[] Cells;
        public double Metres;
    }

    public sealed class Pair
    {
        // The shortest path need not be a member of the independently verified pair.
        public Path Shortest, A, B;
        public int IslandCell, IslandRadius, BufferCells, FarPercent;
        public int EnclosedCells;
    }

    public sealed class BlindEnd
    {
        public int Tip, Neck, Radius, Area;
    }

    public sealed class Map
    {
        public const double Step = 2.5;
        public const string Version = "0.1";
        public readonly Settings Config;
        public readonly int W, H;
        public readonly int Variant;
        public readonly List<Landmark> Marks = new List<Landmark>();
        public readonly List<BlindEnd> BlindEnds = new List<BlindEnd>();
        public readonly Pair[] Routes = new Pair[3];
        public readonly int[] Areas = new int[5];
        public readonly byte[] Tiles;
        public readonly byte[] Fixed;
        public readonly List<int> Tips = new List<int>();
        public int LargestRadius, LargestCell;
        public int Epoch, Opened, Closed, Changes;
        internal string Rejection;
        public DriftMode Mode;
        public int Count { get { return W * H; } }
        public int Start { get { return Marks[0].Cell; } }
        public double WalkableKm2 { get { return Areas[(int)Ground.Floor] * Step * Step * 0.000001; } }

        public Map(Settings config, int variant)
            : this(config, variant, 960 + config.Size * 480, 640 + config.Size * 320) { }

        public Map(Settings config, int variant, int width, int height)
        {
            Config = config.Copy();
            Variant = variant; W = width; H = height;
            Tiles = new byte[Count]; Fixed = new byte[Count];
        }

        public int Id(int x, int y) { return x + y * W; }
        public int Id(Point2 p) { return Id((int)Math.Round(p.X), (int)Math.Round(p.Y)); }
        public Point2 Pos(int i) { return new Point2(i % W, i / W); }
        public bool Free(int i) { return (uint)i < Count && Tiles[i] == (byte)Ground.Floor; }

        public int Chebyshev(int a, int b)
        {
            return Math.Max(Math.Abs(a % W - b % W), Math.Abs(a / W - b / W));
        }

        // Stable fingerprint of geography only. Display and route selections do not enter it.
        public string Fingerprint()
        {
            unchecked
            {
                ulong value = 14695981039346656037ul;
                for (int i = 0; i < Count; ++i)
                    value = (value ^ (uint)(Tiles[i] | (Fixed[i] << 4))) * 1099511628211ul;
                foreach (var m in Marks) value = (value ^ (uint)m.Cell) * 1099511628211ul;
                return value.ToString("x16");
            }
        }
    }

    // Counter-based streams. No dependency on System.Random, process hash salts, or wall time.
    internal sealed class Dice
    {
        uint state;
        public Dice(int seed, int stream)
        {
            unchecked { state = Mix((uint)seed ^ Mix((uint)stream + 0xe9a4f136u)); }
        }
        public static uint Mix(uint v)
        {
            unchecked
            {
                v ^= v >> 16; v *= 0x7feb352du; v ^= v >> 15;
                v *= 0x846ca68bu; return v ^ (v >> 16);
            }
        }
        public double Unit()
        {
            unchecked { state += 0x9e3779b9u; return Mix(state) / 4294967296.0; }
        }
        public double Range(double a, double b) { return a + (b - a) * Unit(); }
        public int Index(int count) { return (int)(Unit() * count); }
        public double Turn() { return Unit() * 2 * Math.PI; }
    }

    internal static class Stone
    {
        static double At(uint seed, int x, int y)
        {
            unchecked { return Dice.Mix(seed ^ ((uint)x * 0x9e3779b9u + (uint)y * 0x6a09e667u)) / 2147483648.0 - 1; }
        }

        // Value noise on a rotated lattice. The caller chooses the structural wavelength.
        public static double Noise(uint seed, double x, double y)
        {
            double u = .8 * x + .6 * y, v = .8 * y - .6 * x;
            int ix = (int)Math.Floor(u), iy = (int)Math.Floor(v);
            u -= ix; v -= iy; u *= u * (3 - 2 * u); v *= v * (3 - 2 * v);
            double a = At(seed, ix, iy), b = At(seed, ix + 1, iy);
            double c = At(seed, ix, iy + 1), d = At(seed, ix + 1, iy + 1);
            return (a + (b - a) * u) * (1 - v) + (c + (d - c) * u) * v;
        }
    }
}
