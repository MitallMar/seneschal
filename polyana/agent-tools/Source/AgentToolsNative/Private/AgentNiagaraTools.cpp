// AgentTools: Niagara module inputs that the editor toolset cannot reach (08.12.2026).
// NiagaraToolset_System does not open the stacks of GPU fluid emitters (Grid3D_Gas_Master_Emitter): the emitter summary
// (dissipation, vorticity, turbulence, buoyancy, render step size...) is unreachable. Local module input values live in
// each script's RapidIterationParameters ("Constants.<Emitter>.<Module>.<Input>") — these tools list and set them directly.

#include "AgentNativeTools.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Misc/PackageName.h"
#include "NiagaraCommon.h"
#include "NiagaraComponent.h"
#include "NiagaraEmitter.h"
#include "NiagaraEmitterHandle.h"
#include "NiagaraParameterStore.h"
#include "NiagaraScript.h"
#include "NiagaraSystem.h"
#include "NiagaraTypes.h"
#include "Policies/CondensedJsonPrintPolicy.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "UObject/UObjectIterator.h"

namespace AgentNiagaraTools
{
    struct FScriptRef
    {
        UNiagaraScript* Script = nullptr;
        FString Owner;
    };

    static FString ToJson(const TSharedRef<FJsonObject>& Object)
    {
        FString Output;
        const TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> Writer =
            TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Output);
        FJsonSerializer::Serialize(Object, Writer);
        return Output;
    }

    static FString Fail(const FString& Message)
    {
        TSharedRef<FJsonObject> Out = MakeShared<FJsonObject>();
        Out->SetBoolField(TEXT("ok"), false);
        Out->SetStringField(TEXT("error"), Message);
        return ToJson(Out);
    }

    static UNiagaraSystem* LoadSystem(const FString& Path)
    {
        FString P = Path;
        if (!P.Contains(TEXT(".")))
        {
            P += TEXT(".") + FPackageName::GetShortName(P);
        }
        return LoadObject<UNiagaraSystem>(nullptr, *P);
    }

    static void Collect(UNiagaraSystem* System, TArray<FScriptRef>& Out)
    {
        if (UNiagaraScript* S = System->GetSystemSpawnScript()) { Out.Add({S, TEXT("System")}); }
        if (UNiagaraScript* S = System->GetSystemUpdateScript()) { Out.Add({S, TEXT("System")}); }
        for (const FNiagaraEmitterHandle& Handle : System->GetEmitterHandles())
        {
            FVersionedNiagaraEmitterData* Data = Handle.GetEmitterData();
            if (!Data)
            {
                continue;
            }
            TArray<UNiagaraScript*> Scripts;
            Data->GetScripts(Scripts, false, false);
            for (UNiagaraScript* S : Scripts)
            {
                if (S)
                {
                    Out.Add({S, Handle.GetName().ToString()});
                }
            }
        }
    }

    static int32 FloatCount(const FNiagaraTypeDefinition& Type)
    {
        if (Type == FNiagaraTypeDefinition::GetFloatDef()) { return 1; }
        if (Type == FNiagaraTypeDefinition::GetVec2Def()) { return 2; }
        if (Type == FNiagaraTypeDefinition::GetVec3Def() || Type == FNiagaraTypeDefinition::GetPositionDef()) { return 3; }
        if (Type == FNiagaraTypeDefinition::GetVec4Def() || Type == FNiagaraTypeDefinition::GetColorDef() ||
            Type == FNiagaraTypeDefinition::GetQuatDef()) { return 4; }
        return 0;
    }

    // Rapid-iteration copies of bool/int types do not compare equal to GetBoolDef()/GetIntDef() (other type flags),
    // so they are recognised by name.
    static bool IsBool(const FNiagaraTypeDefinition& Type)
    {
        return Type == FNiagaraTypeDefinition::GetBoolDef() || Type.GetName() == TEXT("NiagaraBool");
    }

    static bool IsIntLike(const FNiagaraTypeDefinition& Type)
    {
        return Type == FNiagaraTypeDefinition::GetIntDef() || Type.GetName() == TEXT("NiagaraInt32") || Type.IsEnum();
    }

    static FString ValueToString(const FNiagaraTypeDefinition& Type, const uint8* Data)
    {
        if (!Data)
        {
            return TEXT("<no data>");
        }
        if (IsBool(Type))
        {
            return (*reinterpret_cast<const int32*>(Data) != 0) ? TEXT("true") : TEXT("false");
        }
        if (IsIntLike(Type))
        {
            return FString::FromInt(*reinterpret_cast<const int32*>(Data));
        }
        const int32 N = FloatCount(Type);
        if (N > 0)
        {
            TArray<FString> Parts;
            for (int32 i = 0; i < N; ++i)
            {
                Parts.Add(FString::SanitizeFloat(reinterpret_cast<const float*>(Data)[i]));
            }
            return FString::Join(Parts, TEXT(","));
        }
        return FString::Printf(TEXT("<%s, %d bytes>"), *Type.GetName(), Type.GetSize());
    }

    static bool ParseValue(const FNiagaraTypeDefinition& Type, const FString& Text, TArray<uint8>& OutBytes, FString& Error)
    {
        OutBytes.SetNumZeroed(Type.GetSize());
        if (IsBool(Type))
        {
            const bool b = Text.TrimStartAndEnd().ToBool();
            const int32 V = b ? FNiagaraBool::True : FNiagaraBool::False;
            FMemory::Memcpy(OutBytes.GetData(), &V, sizeof(int32));
            return true;
        }
        if (IsIntLike(Type))
        {
            const int32 V = FCString::Atoi(*Text.TrimStartAndEnd());
            FMemory::Memcpy(OutBytes.GetData(), &V, sizeof(int32));
            return true;
        }
        const int32 N = FloatCount(Type);
        if (N == 0)
        {
            Error = FString::Printf(TEXT("type %s is not supported"), *Type.GetName());
            return false;
        }
        TArray<FString> Parts;
        Text.Replace(TEXT(" "), TEXT(",")).ParseIntoArray(Parts, TEXT(","), true);
        if (Parts.Num() != N)
        {
            Error = FString::Printf(TEXT("type %s needs %d numbers, got %d"), *Type.GetName(), N, Parts.Num());
            return false;
        }
        for (int32 i = 0; i < N; ++i)
        {
            const float F = FCString::Atof(*Parts[i]);
            FMemory::Memcpy(OutBytes.GetData() + i * sizeof(float), &F, sizeof(float));
        }
        return true;
    }

    static int32 CountComponents(const UNiagaraSystem* System)
    {
        int32 N = 0;
        for (TObjectIterator<UNiagaraComponent> It; It; ++It)
        {
            if (It->GetAsset() == System && !It->IsTemplate() && It->GetWorld())
            {
                ++N;
            }
        }
        return N;
    }

    // Same helper the Niagara editor uses after Apply/Compile: destroys (or reinitializes) every instance of the system
    // and recreates it when the context commits.
    static int32 RestartInstances(UNiagaraSystem* System, bool bDestroy)
    {
        const int32 N = CountComponents(System);
        FNiagaraSystemUpdateContext Ctx;
        Ctx.SetDestroyOnAdd(bDestroy);
        Ctx.Add(System, true);
        Ctx.CommitUpdate();
        return N;
    }
}

FString UAgentNativeTools::ResetNiagaraSystem(const FString& SystemPath, bool bDestroyInstances)
{
    using namespace AgentNiagaraTools;
    UNiagaraSystem* System = LoadSystem(SystemPath);
    if (!System)
    {
        return Fail(TEXT("system not found: ") + SystemPath);
    }
    System->WaitForCompilationComplete(true, false);
    const int32 N = RestartInstances(System, bDestroyInstances);
    TSharedRef<FJsonObject> Out = MakeShared<FJsonObject>();
    Out->SetBoolField(TEXT("ok"), true);
    Out->SetNumberField(TEXT("components"), N);
    return ToJson(Out);
}

FString UAgentNativeTools::ListNiagaraParameters(const FString& SystemPath, const FString& NameFilter)
{
    using namespace AgentNiagaraTools;
    UNiagaraSystem* System = LoadSystem(SystemPath);
    if (!System)
    {
        return Fail(TEXT("system not found: ") + SystemPath);
    }
    TArray<FScriptRef> Scripts;
    Collect(System, Scripts);
    TArray<TSharedPtr<FJsonValue>> Items;
    TSet<FString> Seen;
    for (const FScriptRef& Ref : Scripts)
    {
#if WITH_EDITORONLY_DATA
        TArray<FNiagaraVariable> Vars;
        Ref.Script->RapidIterationParameters.GetParameters(Vars);
        const FString Usage = StaticEnum<ENiagaraScriptUsage>()->GetNameStringByValue((int64)Ref.Script->GetUsage());
        for (const FNiagaraVariable& Var : Vars)
        {
            const FString Name = Var.GetName().ToString();
            if (!NameFilter.IsEmpty() && !Name.Contains(NameFilter))
            {
                continue;
            }
            const FString Value = ValueToString(Var.GetType(), Ref.Script->RapidIterationParameters.GetParameterData(Var));
            const FString Key = Name + TEXT("|") + Value;
            if (Seen.Contains(Key))
            {
                continue;   // the same constant is mirrored in several scripts (spawn/update/GPU)
            }
            Seen.Add(Key);
            TSharedRef<FJsonObject> Item = MakeShared<FJsonObject>();
            Item->SetStringField(TEXT("name"), Name);
            Item->SetStringField(TEXT("type"), Var.GetType().GetName());
            Item->SetStringField(TEXT("value"), Value);
            Item->SetStringField(TEXT("owner"), Ref.Owner);
            Item->SetStringField(TEXT("usage"), Usage);
            Items.Add(MakeShared<FJsonValueObject>(Item));
        }
#endif
    }
    TSharedRef<FJsonObject> Out = MakeShared<FJsonObject>();
    Out->SetBoolField(TEXT("ok"), true);
    Out->SetNumberField(TEXT("count"), Items.Num());
    Out->SetArrayField(TEXT("parameters"), Items);
    return ToJson(Out);
}

FString UAgentNativeTools::SetNiagaraParameter(const FString& SystemPath, const FString& ParameterName, const FString& Value, bool bCompile)
{
    using namespace AgentNiagaraTools;
    UNiagaraSystem* System = LoadSystem(SystemPath);
    if (!System)
    {
        return Fail(TEXT("system not found: ") + SystemPath);
    }
    TArray<FScriptRef> Scripts;
    Collect(System, Scripts);
    int32 Changed = 0;
    FString TypeName, Error;
    System->Modify();
    for (const FScriptRef& Ref : Scripts)
    {
#if WITH_EDITORONLY_DATA
        TArray<FNiagaraVariable> Vars;
        Ref.Script->RapidIterationParameters.GetParameters(Vars);
        for (const FNiagaraVariable& Var : Vars)
        {
            if (Var.GetName().ToString() != ParameterName)
            {
                continue;
            }
            TArray<uint8> Bytes;
            if (!ParseValue(Var.GetType(), Value, Bytes, Error))
            {
                return Fail(Error);
            }
            Ref.Script->Modify();
            Ref.Script->RapidIterationParameters.SetParameterData(Bytes.GetData(), Var, false);
            TypeName = Var.GetType().GetName();
            ++Changed;
        }
#endif
    }
    if (Changed == 0)
    {
        return Fail(TEXT("parameter not found (use ListNiagaraParameters): ") + ParameterName);
    }
    if (bCompile)
    {
        // 08.12.2026: before, the tool returned as soon as the VM scripts compiled; running GPU fluid instances in the
        // editor stayed dead until the editor restarted. Now: wait for the GPU shaders too, then restart the running
        // instances the way the Niagara editor does after Apply (that path kept the fire alive).
        System->RequestCompile(false);
        System->WaitForCompilationComplete(true, false);
        AgentNiagaraTools::RestartInstances(System, true);
    }
    System->MarkPackageDirty();
    TSharedRef<FJsonObject> Out = MakeShared<FJsonObject>();
    Out->SetBoolField(TEXT("ok"), true);
    Out->SetStringField(TEXT("type"), TypeName);
    Out->SetNumberField(TEXT("scripts_changed"), Changed);
    Out->SetBoolField(TEXT("compiled"), bCompile);
    return ToJson(Out);
}
