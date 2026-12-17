"""Create a copy-only editor module from the exact approved preview loop."""

import shutil
from pathlib import Path

w = Path.cwd()
shutil.copytree(Path(__file__).resolve().parents[1] / "Host", w / "Host")
f = next((w / "Host").rglob("BogMask.cpp"))
s = f.read_text()
s = (
    s[: s.index("        if (After")]
    + r"""
        if (Before!=119156 || After!=80449 || Step!=1) return;
        auto* Spawn=LoadObject<UTexture2D>(nullptr, TEXT("/Game/Polyana/Materials/Textures/T_GF_RippleSpawn.T_GF_RippleSpawn"));
        TArray64<uint8> Weights;
        if(!Spawn || Spawn->Source.GetFormat()!=TSF_BGRA8 || !Spawn->Source.GetMipData(Weights,0)) return;
        const FString Root = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir());
        if (!FFileHelper::SaveArrayToFile(Input,*(Root/TEXT("old.g8"))) ||
            !FFileHelper::SaveArrayToFile(Output,*(Root/TEXT("olive.g8"))) ||
            !FFileHelper::SaveArrayToFile(Weights,*(Root/TEXT("spawn.bgra")))) return;
        Mask->Modify();
        Mask->PreEditChange(nullptr);
        Mask->Source.Init(Size, Size, 1, 1, TSF_G8, Output.GetData());
        Mask->MipGenSettings=TMGS_SimpleAverage;
        Mask->NeverStream=true;
        Mask->PostEditChange();
        UE_LOG(LogTemp, Display, TEXT("BogMask staged threshold .45 %d -> %d"), Before, After);
    }

"""
    + s[s.index("public:") :]
)
s = s.replace(
    'TEXT("BogMaskTrial"))) return;',
    """TEXT("BogMaskTrial"))
            || !FPaths::IsSamePath(FPaths::ProjectDir(),TEXT("C:/Polyana/_work/WaterFlight1712/Copy/"))) return;""",
)
s = s.replace("BogMask.Preview", "BogMask.Stage").replace(
    "One transient preview until this editor exits", "Stage mask on a copy only"
)
s = s.replace(
    "// Editor-only, one dedicated process. Keep the transient texture alive until exit.",
    '#include "Misc/FileHelper.h"',
)
s = (
    s.replace("    TStrongObjectPtr<UTexture2D> Preview;", "")
    .replace("Preview.IsValid() || ", "")
    .replace("        Preview.Reset();", "")
)
f.write_text(s)
