using System.Numerics;
using System.Reflection;
using System.Text.Json;
using Island.App;
using Island.Core;
using Island.Physics;
using Island.Render;
using Island.Sim;
using SDL;
using static SDL.SDL3;

// Export DATA.json PICTURES
var (data, pictures) = (args[0], args[1]);
Directory.CreateDirectory(pictures);

object Item(ItemKind k) => new
{
    k.Id, k.Name, k.Kilos, k.Price, k.Kcal, k.Litres, k.Seconds, Leaves = k.Leaves, k.Cast, k.InShop, k.AtMarket, k.TownOnly, k.Usual, Wear = k.Wear.ToString(), k.Places, k.PlacesInWater, k.Holds, k.KeepsHours, k.OpenHours, k.Raw,
    Macros = new[] { k.Macros.Protein, k.Macros.Fat, k.Macros.Carbs }, k.Bites, k.Opens, Quality = k.Quality.ToString(), Cure = k.Cure.ToString(), k.AtClinic, k.Warm, k.Dry, k.Shade, k.Sleeps, k.Alcohol, k.Habit, k.Smokes, k.Far, k.Sinks, k.Heavy, k.Lifted, k.Landed, k.Salvage, k.Goods, k.Firm, k.Contraband, k.Vanishes,
    k.Fills, k.Edible,
};

var boats = typeof(BoatClass).GetFields(BindingFlags.Public | BindingFlags.Static).Where(f => f.FieldType == typeof(BoatClass)).Select(f => (BoatClass)f.GetValue(null)!)
    .Concat(typeof(BoatClass).GetProperties(BindingFlags.Public | BindingFlags.Static).Where(p => p.PropertyType == typeof(BoatClass)).Select(p => (BoatClass)p.GetValue(null)!)).Distinct().ToList();
var about = typeof(BoatClass).GetProperties(BindingFlags.Public | BindingFlags.Instance).Where(p => p.PropertyType == typeof(string) || p.PropertyType == typeof(float) || p.PropertyType == typeof(int) || p.PropertyType == typeof(bool)).ToList();
object? Private(Type type, string name) => type.GetField(name, BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Public)?.GetValue(null);
List<string> Show(System.Collections.IEnumerable? list) => list == null ? [] : [.. list.Cast<object>().Select(o => o.ToString()!)];

var all = new
{
    Items = Items.All.Select(Item).ToList(),
    Recipes = Recipes.All.Select(r => new { r.Id, r.Makes, r.Count, At = r.At.ToString(), r.Seconds, Needs = r.Needs.Select(n => new { n.Item, n.Count }), r.Any }).ToList(),
    Smoked = Items.All.Select(i => (i.Id, To: Recipes.Smoked(i.Id))).Where(x => x.To != null).ToDictionary(x => x.Id, x => x.To),
    Dried = Items.All.Select(i => (i.Id, To: Recipes.Dried(i.Id))).Where(x => x.To != null).ToDictionary(x => x.Id, x => new { x.To!.Value.Item, x.To!.Value.Salted }),
    Forage = Forage.All.Select(f => new { f.Item, On = f.On.ToString(), f.Most, f.PerDay, f.Low, f.High, f.Storms }).ToList(),
    Loot = Loot.All.Select(l => new { l.What, l.Name, l.Tool, l.Seconds, l.Finds, l.Days, Table = l.Table.Select(t => new { t.Item, t.Weight, t.Most }) }).ToList(),
    Beach = ((System.Collections.IEnumerable)Private(typeof(Beach), "Finds")!).Cast<(string Item, int Weight)>().Select(t => new { t.Item, t.Weight }).ToList(),
    Crates = ((System.Collections.IEnumerable)Private(typeof(Items), "InCrates")!).Cast<(string Id, int Count)>().Select(t => new { Item = t.Id, Most = t.Count }).ToList(),
    Wrecks = Enum.GetValues<WreckKind>().Select(k => new { Kind = k.ToString(), Holds = Wrecks.Holds(k).Select(h => h.What) }).ToList(),
    Trade = Trade.Goods.Select(g => new { g.Id, g.Name, g.Kilos, g.Price }).ToList(),
    Brews = Brew.Styles.Select(s => new { s.Id, s.Name, s.Strong, s.Price, s.Water, Needs = s.Needs.Select(n => new { n.Item, n.Count }), Worth = Enumerable.Range(1, 5).Select(g => Brew.Worth(s, g)) }).ToList(),
    Pieces = Pieces.All.Select(p => new { p.Id, p.Name, p.Tip, p.Model, Needs = p.Needs.Select(n => new { n.Item, n.Count }) }).ToList(),
    Ventures = Ventures.All.Select(v => new { v.Name, v.Says, v.Upkeep, v.Asks, v.Most, Needs = v.Needs.Select(n => Ventures.NameOf(n)) }).ToList(),
    Boats = boats.Select(b => about.ToDictionary(p => p.Name, p => p.GetValue(b))).ToList(),
    Cures = Enum.GetNames<Cure>(),
    Hurts = Enum.GetNames<Hurt>(),
    Spots = Enum.GetNames<SpotKind>(),
    Fish = Show((System.Collections.IEnumerable?)Private(typeof(Fishing), "Kinds")),
};
File.WriteAllText(data, JsonSerializer.Serialize(all, new JsonSerializerOptions { WriteIndented = true }));

if (!SDL_Init(SDL_InitFlags.SDL_INIT_VIDEO))
{
    throw new GameException("SDL");
}

using (var gpu = new Gpu(false, null))
using (var renderer = new SceneRenderer(gpu))
{
    var models = new ModelArt(renderer);
    var picture = typeof(ItemIcons).GetMethod("Picture", BindingFlags.NonPublic | BindingFlags.Static)!;
    foreach (var kind in Items.All)
    {
        if (models.LookOf(kind.Id) is not { } look)
        {
            Console.WriteLine($"no picture of {kind.Id}");
            continue;
        }

        foreach (var (size, suffix) in new[] { (48, ""), (160, "-large") })
        {
            Png.Write(Path.Combine(pictures, $"{kind.Id}{suffix}.png"), size, size, (byte[])picture.Invoke(null, [models, kind, look, size])!);
        }
    }

    // Boats, animals and large things, from the side and a little above.
    foreach (var (name, what, turn) in new (string, string[], float)[]
    {
        ("rowboat", ["rowboat"], 0.7f), ("outboard", ["outboard", "motor"], 0.7f), ("motorboat", ["motorboat"], 0.7f), ("skiff", ["skiff"], 0.7f), ("taxi", ["taxi", "taxisign", "motor"], 0.7f), ("ferry", ["ferry"], 0.7f), ("trawler", ["trawler"], 0.7f),
        ("jetski", ["jetski"], 0.7f), ("seaplane", ["seaplane"], 0.7f), ("cargo", ["cargo"], 0.7f), ("yacht", ["yacht"], 0.7f), ("liner", ["liner"], 0.7f), ("blimp", ["blimp"], 0.7f), ("blimpdown", ["blimpdown"], 0.7f), ("wreck_trawler", ["wreck_trawler"], 0.7f),
        ("wreck_plane", ["wreck_plane"], 0.7f), ("wreck_barge", ["wreck_barge"], 0.7f), ("boar", ["boar"], 0.8f), ("monkey", ["monkey"], 3.6f), ("snake", ["snake"], 0.8f), ("gull", ["gull"], 0.7f), ("goat", ["goat"], 0.8f), ("beachbar", ["beachbar"], 3.6f), ("cabin", ["cabin"], 3.6f),
        ("cannery", ["cannery"], 3.6f), ("statue", ["statue"], 3.5f), ("goldtoilet", ["goldtoilet"], 3.5f), ("aquarium", ["aquarium"], 3.5f), ("brewbarrel", ["brewbarrel"], 0.6f), ("smoker", ["smoker"], 3.6f), ("workbench", ["workbench"], 0.6f), ("net", ["net"], 0.6f), ("crabpot", ["crabpot"], 0.6f),
        ("raincatcher", ["raincatcher"], 0.6f), ("solarstill", ["solarstill"], 0.6f), ("hammock", ["hammock"], 0.6f), ("cot", ["cot"], 0.6f), ("rack", ["rack"], 0.6f), ("saltpan", ["saltpan"], 0.6f), ("seachest", ["seachest"], 3.6f), ("generator", ["generator"], 0.6f), ("solar", ["solar"], 3.6f),
        ("barricade", ["barricade"], 0.6f), ("owl", ["owl"], 3.6f), ("wheelbarrow", ["wheelbarrow"], 0.6f), ("campfire", ["campfire"], 0.6f), ("phone", ["phone"], 3.3f), ("crabtrack", ["crabtrack"], 0.6f), ("piece_foundation", ["piece_foundation"], 2.6f),
    })
    {
        var place = Matrix4x4.CreateRotationY(turn) * Matrix4x4.CreateRotationX(0.42f);
        var shapes = what.SelectMany(models.Shapes).ToList();
        if (shapes.Count == 0)
        {
            Console.WriteLine($"no model {name}");
            continue;
        }

        var points = shapes.SelectMany(s => s.Positions.Select(p => Vector3.Transform(p, place))).ToList();
        var (low, high) = (points.Aggregate(Vector3.Min), points.Aggregate(Vector3.Max));
        const int wide = 320;
        var scale = (wide - 8) / MathF.Max(high.X - low.X, (high.Y - low.Y) * 1.3f);
        var tall = Math.Clamp((int)((high.Y - low.Y) * scale) + 8, 40, 300);
        var studio = new Studio(wide, tall) { Light = (0.75f, 0.6f) };
        var to = place * Matrix4x4.CreateTranslation(-(low + high) / 2) * Matrix4x4.CreateScale(scale) * Matrix4x4.CreateTranslation(wide / 2f, tall / 2f, 0);
        foreach (var part in shapes)
        {
            var texture = models.Source(part.Name.Split('.')[0]);
            studio.Take(part, texture, texture.Pixels, to);
        }

        studio.Edge(16, 18, 22);
        Directory.CreateDirectory(Path.Combine(pictures, "..", "models"));
        Png.Write(Path.Combine(pictures, "..", "models", name + ".png"), wide, tall, studio.Pixels);
    }

    // Parts of houses.
    ItemIcons.AddPieces(renderer.Canvas.Sheet, models);
    foreach (var info in Pieces.All)
    {
        var turn = info.Kind == PieceKind.Roof ? Matrix4x4.CreateRotationY(0.5f) * Matrix4x4.CreateRotationX(0.35f) : Matrix4x4.CreateRotationY(MathF.PI - 0.5f) * Matrix4x4.CreateRotationX(0.42f);
        var shapes = models.Shapes(info.Model).Where(s => !s.Name.EndsWith(".posts", StringComparison.Ordinal)).Concat(info.Kind == PieceKind.Door ? models.Shapes("piece_leaf") : []).ToList();
        Matrix4x4 Own(Island.World.ModelPart part) => part.Name.StartsWith("piece_leaf", StringComparison.Ordinal) ? Matrix4x4.CreateTranslation(-0.49f, 0, -1) * turn : turn;
        var points = shapes.SelectMany(s => s.Positions.Select(p => Vector3.Transform(p, Own(s)))).ToList();
        var (low, high) = (points.Aggregate(Vector3.Min), points.Aggregate(Vector3.Max));
        var scale = Matrix4x4.CreateTranslation(-(low + high) / 2) * Matrix4x4.CreateScale(92 / MathF.Max(high.X - low.X, high.Y - low.Y)) * Matrix4x4.CreateTranslation(48, 48, 0);
        var studio = new Studio(96, 96) { Light = (0.75f, 0.6f) };
        foreach (var part in shapes)
        {
            var texture = models.Source(part.Name.Split('.')[0]);
            studio.Take(part, texture, texture.Pixels, Own(part) * scale);
        }

        studio.Edge(16, 18, 22);
        Png.Write(Path.Combine(pictures, "..", "models", info.Model + ".png"), 96, 96, studio.Pixels);
    }
    File.WriteAllLines(Path.Combine(pictures, "..", "models.txt"), models.Names.Order(StringComparer.Ordinal));
}

SDL_Quit();
