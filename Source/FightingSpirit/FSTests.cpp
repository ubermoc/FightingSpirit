// Automation tests: Automation RunTests FS
#include "Misc/AutomationTest.h"

#include "AbilitySystemComponent.h"
#include "Animation/AnimInstance.h"
#include "Camera/CameraActor.h"
#include "GameFramework/PlayerController.h"
#include "Animation/AnimSequenceBase.h"
#include "Engine/Engine.h"
#include "Engine/SkeletalMesh.h"
#include "Animation/Skeleton.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/World.h"
#include "ImageUtils.h"
#include "Dom/JsonObject.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/Material.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "FSAbilities.h"
#include "FSAreaBuilder.h"
#include "FSAttributeSet.h"
#include "FSCharacter.h"
#include "FSPropTarget.h"
#include "FSControllerDiag.h"
#include "FSScenarioSubsystem.h"
#include "FSTags.h"
#include "FSTuning.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace FSTest
{
	constexpr EAutomationTestFlags Flags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;

	/** Minimal game world for actor-level tests (no game mode, no map). */
	struct FScopedTestWorld
	{
		UWorld* World = nullptr;
		FScopedTestWorld()
		{
			World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("FSTestWorld"));
			FWorldContext& Ctx = GEngine->CreateNewWorldContext(EWorldType::Game);
			Ctx.SetCurrentWorld(World);
			World->InitializeActorsForPlay(FURL());
			World->BeginPlay();
		}
		~FScopedTestWorld()
		{
			if (World)
			{
				GEngine->DestroyWorldContext(World);
				World->DestroyWorld(false);
			}
		}
	};

	AFSCharacter* SpawnFighter(UWorld* World, const FVector& Loc = FVector(0, 0, 200))
	{
		FActorSpawnParameters P;
		P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AFSCharacter* C = World->SpawnActor<AFSCharacter>(AFSCharacter::StaticClass(), Loc, FRotator::ZeroRotator, P);
		if (C) { C->InitAbilitySystem(); }   // idempotent; BeginPlay may already have done it
		return C;
	}
}

// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSAttributesClampTest, "FS.Attributes.Clamp", FSTest::Flags)
bool FFSAttributesClampTest::RunTest(const FString& Parameters)
{
	AddErrorIfFalse(FMath::IsNearlyEqual(UFSAttributeSet::ClampToRange(-5.f, 100.f), 0.f), TEXT("negative clamps to 0"));
	AddErrorIfFalse(FMath::IsNearlyEqual(UFSAttributeSet::ClampToRange(150.f, 100.f), 100.f), TEXT("above max clamps to max"));
	AddErrorIfFalse(FMath::IsNearlyEqual(UFSAttributeSet::ClampToRange(42.f, 100.f), 42.f), TEXT("in range unchanged"));
	AddErrorIfFalse(FMath::IsNearlyEqual(UFSAttributeSet::ClampToRange(10.f, -1.f), 0.f), TEXT("negative max treated as 0"));

	const UFSAttributeSet* Set = NewObject<UFSAttributeSet>();
	AddErrorIfFalse(FMath::IsNearlyEqual(Set->GetHealth(), FSTuning::MaxHealth), TEXT("Health starts at max"));
	AddErrorIfFalse(FMath::IsNearlyEqual(Set->GetKi(), FSTuning::StartKi), TEXT("Ki starts at StartKi"));
	AddErrorIfFalse(FMath::IsNearlyEqual(Set->GetStamina(), FSTuning::MaxStamina), TEXT("Stamina starts at max"));
	return true;
}

// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSAssetsLoadTest, "FS.Assets.Load", FSTest::Flags)
bool FFSAssetsLoadTest::RunTest(const FString& Parameters)
{
	auto Check = [this](UObject* Obj, const TCHAR* Path)
	{
		AddErrorIfFalse(Obj != nullptr, FString::Printf(TEXT("failed to load %s"), Path));
	};
	const TCHAR* Mesh = TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple");
	Check(LoadObject<USkeletalMesh>(nullptr, Mesh), Mesh);
	const TCHAR* Abp = TEXT("/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed.ABP_Unarmed_C");
	Check(LoadClass<UAnimInstance>(nullptr, Abp), Abp);
	for (const TCHAR* Anim : {
		TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_01.MM_Attack_01"),
		TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_02.MM_Attack_02"),
		TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_03.MM_Attack_03") })
	{
		Check(LoadObject<UAnimSequenceBase>(nullptr, Anim), Anim);
	}
	for (const TCHAR* Shape : { TEXT("cube"), TEXT("cylinder"), TEXT("sphere"), TEXT("cone"), TEXT("plane") })
	{
		const TCHAR* Path = AFSAreaBuilder::ShapeMeshPath(Shape);
		AddErrorIfFalse(Path != nullptr, FString::Printf(TEXT("no mesh path for shape %s"), Shape));
		if (!Path) { continue; }
		UStaticMesh* SM = LoadObject<UStaticMesh>(nullptr, Path);
		Check(SM, Path);
		if (SM) { AddInfo(FString::Printf(TEXT("%s bounds size %s origin %s"), Shape, *(SM->GetBounds().BoxExtent * 2).ToString(), *SM->GetBounds().Origin.ToString())); }
	}
	AddErrorIfFalse(AFSAreaBuilder::ShapeMeshPath(TEXT("prism")) == nullptr, TEXT("prism is procedural"));

	UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, AFSAreaBuilder::BaseMaterialPath());
	Check(Base, AFSAreaBuilder::BaseMaterialPath());
	Check(LoadObject<UMaterialInterface>(nullptr, AFSAreaBuilder::FallbackMaterialPath()), AFSAreaBuilder::FallbackMaterialPath());
	if (Base)
	{
		FLinearColor Color;
		const bool bHasColor = Base->GetVectorParameterValue(FHashedMaterialParameterInfo(AFSAreaBuilder::ColorParamName()), Color);
		AddErrorIfFalse(bHasColor, TEXT("BasicShapeMaterial has no vector parameter 'Color'"));
		TArray<FMaterialParameterInfo> Infos;
		TArray<FGuid> Ids;
		Base->GetAllVectorParameterInfo(Infos, Ids);
		for (const FMaterialParameterInfo& I : Infos) { AddInfo(FString::Printf(TEXT("BasicShapeMaterial vector param: %s"), *I.Name.ToString())); }
	}
	return true;
}

// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSAreaParseTest, "FS.Area.ParseJson", FSTest::Flags)
bool FFSAreaParseTest::RunTest(const FString& Parameters)
{
	const FString Json = TEXT(R"JSON({
	  "name": "unit",
	  "env": { "sun_pitch": -15, "sun_yaw": 225, "sun_intensity": 6.0, "sun_color": [1.0,0.93,0.82],
	           "sun_source_angle": 2.5, "sun_source_soft_angle": 1.0, "sun_shadow_amount": 0.7, "skylight_indirect_intensity": 1.4,
	           "sky_intensity": 1.0, "sky_luminance": [1.2,1.15,1.05], "sky_multi_scatter": 2.0, "fog_density": 0.02, "fog_height_falloff": 0.2, "fog_color": [0.75,0.8,0.85],
	           "exposure_ev": 12.0 },
	  "materials": { "grass": {"color": [0.25,0.42,0.15], "roughness": 0.9}, "wood": {"color": [0.4,0.3,0.2]} },
	  "player_start": { "pos": [10,20,0], "yaw": 90 },
	  "cameras": { "refcam": { "pos": [1,2,3], "rot": [-25,90,0], "fov": 55 } },
	  "objects": [
	    { "name": "Box", "shape": "cube", "pos": [0,0,50], "rot": [0,0,0], "size": [100,200,100], "mat": "wood" },
	    { "shape": "cylinder", "pos": [0,0,0], "size": [30,30,150], "mat": "wood", "collide": false },
	    { "shape": "sphere", "pos": [0,0,0], "size": [50,50,50], "mat": "grass" },
	    { "shape": "cone", "pos": [0,0,0], "size": [50,50,80], "mat": "grass" },
	    { "shape": "plane", "pos": [0,0,0], "size": [1000,1000,0], "mat": "grass" },
	    { "name": "Roof", "shape": "prism", "pos": [0,0,300], "rot": [0,45,0], "size": [400,600,150], "mat": "wood" }
	  ],
	  "spawns": [ { "class": "dummy", "name": "Dummy_Ring", "pos": [300,0,0], "yaw": 180 } ]
	})JSON");

	FFSAreaDef Def;
	FString Error;
	if (!FFSAreaDef::Parse(Json, Def, Error)) { AddError(TEXT("parse failed: ") + Error); return true; }
	AddErrorIfFalse(Def.Name == TEXT("unit"), TEXT("name"));
	AddErrorIfFalse(FMath::IsNearlyEqual(Def.Env.SunPitch, -15.f) && FMath::IsNearlyEqual(Def.Env.ExposureEV, 12.f), TEXT("env"));
	AddErrorIfFalse(Def.Env.FogColor.Equals(FLinearColor(0.75f, 0.8f, 0.85f)), TEXT("fog colour"));
	// R61: sky atmosphere knobs parse; defaults keep old behaviour (white luminance, multi-scatter 1).
	AddErrorIfFalse(Def.Env.SkyLuminance.Equals(FLinearColor(1.2f, 1.15f, 1.05f)) && FMath::IsNearlyEqual(Def.Env.SkyMultiScatter, 2.f), TEXT("sky luminance / multi-scatter"));
	{
		FFSAreaEnv D;
		AddErrorIfFalse(D.SkyLuminance.Equals(FLinearColor::White) && FMath::IsNearlyEqual(D.SkyMultiScatter, 1.f), TEXT("sky knob defaults"));
		AddErrorIfFalse(FMath::IsNearlyEqual(D.SunSourceAngle, 0.5357f) && FMath::IsNearlyEqual(D.SunSourceSoftAngle, 0.f)
			&& FMath::IsNearlyEqual(D.SunShadowAmount, 1.f) && FMath::IsNearlyEqual(D.SkylightIndirectIntensity, 1.f), TEXT("soft-shadow / skylight knob defaults"));
	}
	AddErrorIfFalse(FMath::IsNearlyEqual(Def.Env.SunSourceAngle, 2.5f) && FMath::IsNearlyEqual(Def.Env.SunSourceSoftAngle, 1.f)
		&& FMath::IsNearlyEqual(Def.Env.SunShadowAmount, 0.7f) && FMath::IsNearlyEqual(Def.Env.SkylightIndirectIntensity, 1.4f), TEXT("soft-shadow / skylight knobs"));
	{
		// R66: env.<key> scenario measure keys (FFSAreaEnv::Number) return the parsed values; unknown keys fail.
		// Explicit 1e-6 tolerances: the default-tolerance IsNearlyEqual overload misbehaved on V vs a double
		// literal here (20261213-155129 DBG: diff 1.2e-8, tol 1e-4, still false) - do not "simplify" these back.
		double V = 0.0;
		AddErrorIfFalse(Def.Env.Number(TEXT("sun_source_angle"), V) && FMath::IsNearlyEqual(V, 2.5, 1e-6), TEXT("env number sun_source_angle"));
		AddErrorIfFalse(Def.Env.Number(TEXT("sun_shadow_amount"), V) && FMath::IsNearlyEqual(V, 0.7, 1e-6), TEXT("env number sun_shadow_amount"));
		AddErrorIfFalse(Def.Env.Number(TEXT("exposure_ev"), V) && FMath::IsNearlyEqual(V, 12.0, 1e-6), TEXT("env number exposure_ev"));
		AddErrorIfFalse(Def.Env.Number(TEXT("sun_yaw"), V) && FMath::IsNearlyEqual(V, 225.0, 1e-6), TEXT("env number sun_yaw"));
		double D = 0.0;
		AddErrorIfFalse(!Def.Env.Number(TEXT("sun_color"), D), TEXT("env number rejects non-scalar keys"));
	}
	AddErrorIfFalse(Def.Materials.Num() == 2 && FMath::IsNearlyEqual(Def.Materials[TEXT("grass")].Roughness, 0.9f), TEXT("materials"));
	AddErrorIfFalse(Def.PlayerStartPos.Equals(FVector(10, 20, 0)) && FMath::IsNearlyEqual(Def.PlayerStartYaw, 90.f), TEXT("player_start"));
	AddErrorIfFalse(Def.Cameras.Contains(TEXT("refcam")) && FMath::IsNearlyEqual(Def.Cameras[TEXT("refcam")].Fov, 55.f)
		&& FMath::IsNearlyEqual(Def.Cameras[TEXT("refcam")].Rot.Pitch, -25.0) && FMath::IsNearlyEqual(Def.Cameras[TEXT("refcam")].Rot.Yaw, 90.0), TEXT("cameras"));
	AddErrorIfFalse(Def.Objects.Num() == 6, FString::Printf(TEXT("objects: %d"), Def.Objects.Num()));
	if (Def.Objects.Num() == 6)
	{
		const TCHAR* Shapes[] = { TEXT("cube"), TEXT("cylinder"), TEXT("sphere"), TEXT("cone"), TEXT("plane"), TEXT("prism") };
		for (int32 i = 0; i < 6; ++i) { AddErrorIfFalse(Def.Objects[i].Shape == Shapes[i], FString::Printf(TEXT("shape %d"), i)); }
		AddErrorIfFalse(Def.Objects[0].Name == TEXT("Box") && Def.Objects[0].Size.Equals(FVector(100, 200, 100)), TEXT("cube fields"));
		AddErrorIfFalse(!Def.Objects[1].bCollide && Def.Objects[2].bCollide, TEXT("collide flag"));
		AddErrorIfFalse(FMath::IsNearlyEqual(Def.Objects[5].Rot.Yaw, 45.0) && Def.Objects[5].Mat == TEXT("wood"), TEXT("prism fields"));
	}
	AddErrorIfFalse(Def.Spawns.Num() == 1 && Def.Spawns[0].Class == TEXT("dummy") && Def.Spawns[0].Name == TEXT("Dummy_Ring")
		&& FMath::IsNearlyEqual(Def.Spawns[0].Yaw, 180.f), TEXT("spawns"));

	FFSAreaDef Bad;
	AddErrorIfFalse(!FFSAreaDef::Parse(TEXT(R"({"objects":[{"shape":"torus","pos":[0,0,0],"size":[1,1,1]}]})"), Bad, Error), TEXT("unknown shape rejected"));
	AddErrorIfFalse(!FFSAreaDef::Parse(TEXT("{ not json"), Bad, Error), TEXT("bad JSON rejected"));
	// R34 (bugs): a required position field that is ABSENT must fail the parse like a wrong-length
	// array does; before the fix ReadVec stayed silent and the object / spawn / camera / player
	// start silently defaulted to (0,0,0) and built at the world origin.
	AddErrorIfFalse(!FFSAreaDef::Parse(TEXT(R"({"objects":[{"shape":"cube","size":[1,1,1]}]})"), Bad, Error), TEXT("object missing pos rejected"));
	AddErrorIfFalse(!FFSAreaDef::Parse(TEXT(R"({"objects":[{"shape":"cube","pos":[0,0,0]}]})"), Bad, Error), TEXT("object missing size rejected"));
	AddErrorIfFalse(!FFSAreaDef::Parse(TEXT(R"({"player_start":{"yaw":90}})"), Bad, Error), TEXT("player_start missing pos rejected"));
	AddErrorIfFalse(!FFSAreaDef::Parse(TEXT(R"({"cameras":{"refcam":{"fov":55}}})"), Bad, Error), TEXT("camera missing pos rejected"));
	AddErrorIfFalse(!FFSAreaDef::Parse(TEXT(R"({"spawns":[{"class":"dummy","name":"D"}]})"), Bad, Error), TEXT("spawn missing pos rejected"));
	// R69 (bugs): a NON-NUMBER array element (string / bool / null) used to be read as 0 by
	// AsNumber() - the same silent-zero class as R34, one level down ({"pos":[0,"5",0]} built
	// at Y=0 with no error). Element type must fail the parse like a wrong length does.
	AddErrorIfFalse(!FFSAreaDef::Parse(TEXT(R"({"objects":[{"shape":"cube","pos":[0,"5",0],"size":[1,1,1]}]})"), Bad, Error), TEXT("string element in pos rejected"));
	AddErrorIfFalse(!FFSAreaDef::Parse(TEXT(R"({"objects":[{"shape":"cube","pos":[0,0,0],"size":[1,null,1]}]})"), Bad, Error), TEXT("null element in size rejected"));
	AddErrorIfFalse(!FFSAreaDef::Parse(TEXT(R"({"scatter":[{"meshes":["/Game/M"],"region":{"type":"rect","center":[0,0],"size":[100,100]},"density":1,"scale":[3,"x"]}]}"), Bad, Error), TEXT("string element in scatter range rejected"));
	AddErrorIfFalse(!FFSAreaDef::Parse(TEXT(R"({"scatter":[{"meshes":["/Game/M"],"region":{"type":"rect","center":["0",0],"size":[100,100]},"density":1}]}"), Bad, Error), TEXT("string element in region center rejected"));
	// well-formed floats still parse (the strict check must not reject valid data)
	AddErrorIfFalse(FFSAreaDef::Parse(TEXT(R"({"objects":[{"shape":"cube","pos":[0,2.5,0],"size":[1,1,1]}]})"), Bad, Error),
		FString::Printf(TEXT("float element accepted: %s"), *Error));
	// rot stays optional (defaults to zero rotation) on cameras and objects.
	FFSAreaDef Opt;
	AddErrorIfFalse(FFSAreaDef::Parse(TEXT(R"JSON({"cameras":{"refcam":{"pos":[1,2,3],"fov":55}},
		"objects":[{"shape":"cube","pos":[0,0,0],"size":[1,1,1]}]})JSON"), Opt, Error),
		FString::Printf(TEXT("missing rot accepted (defaults to zero): %s"), *Error));
	AddErrorIfFalse(Opt.Cameras.Contains(TEXT("refcam")) && Opt.Cameras[TEXT("refcam")].Rot.IsZero()
		&& Opt.Objects.Num() == 1 && Opt.Objects[0].Rot.IsZero(), TEXT("optional rot defaults to zero"));
	return true;
}

// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSPlayerSpawnTest, "FS.Player.DeterministicSpawn", FSTest::Flags)
bool FFSPlayerSpawnTest::RunTest(const FString& Parameters)
{
	FFSAreaDef Def;
	FString Error;
	if (!FFSAreaDef::Parse(TEXT(R"JSON({"name":"ps","player_start":{"pos":[10,20,0],"yaw":90}})JSON"), Def, Error))
	{ AddError(TEXT("parse failed: ") + Error); return true; }
	AddErrorIfFalse(Def.bHasPlayerStart, TEXT("player_start sets the flag"));
	const FTransform T = Def.GetPlayerSpawnTransform(90.f);
	AddErrorIfFalse(T.GetLocation().Equals(FVector(10, 20, 90), 0.01) && FMath::IsNearlyEqual(T.Rotator().Yaw, 90.f),
		FString::Printf(TEXT("spawn transform %s yaw %.1f"), *T.GetLocation().ToString(), T.Rotator().Yaw));

	FFSAreaDef Bare;
	AddErrorIfFalse(FFSAreaDef::Parse(TEXT(R"JSON({"objects":[]})JSON"), Bare, Error) && !Bare.bHasPlayerStart,
		TEXT("missing player_start leaves the flag false (snap no-ops)"));

	// The shipped training yard must carry the start the scenarios measure against.
	FFSAreaDef Yard;
	if (!FFSAreaDef::LoadFromFile(TEXT("training_yard"), Yard, Error)) { AddError(TEXT("training_yard: ") + Error); return true; }
	AddErrorIfFalse(Yard.bHasPlayerStart && Yard.PlayerStartPos.Equals(FVector(-338.2, -342.3, 2), 0.1)
		&& FMath::IsNearlyEqual(Yard.PlayerStartYaw, 86.9, 0.05),
		FString::Printf(TEXT("training_yard player_start %s yaw %.1f"), *Yard.PlayerStartPos.ToString(), Yard.PlayerStartYaw));

	// The builder's start marker sits where the snap puts the pawn (marker = feet + half height + 2 cm lift).
	FSTest::FScopedTestWorld TW;
	AFSAreaBuilder* B = TW.World->SpawnActor<AFSAreaBuilder>();
	if (!B) { AddError(TEXT("builder spawn failed")); return true; }
	B->Build(Yard);
	APlayerStart* Start = B->GetPlayerStartActor();
	AddErrorIfFalse(Start != nullptr, TEXT("builder spawns the area's PlayerStart"));
	if (Start)
	{
		const FVector Expected = Yard.PlayerStartPos + FVector(0, 0, 92);
		AddErrorIfFalse(Start->GetActorLocation().Equals(Expected, 0.5) && FMath::IsNearlyEqual(Start->GetActorRotation().Yaw, Yard.PlayerStartYaw, 0.05),
			FString::Printf(TEXT("marker at %s, expected %s"), *Start->GetActorLocation().ToString(), *Expected.ToString()));
	}
	return true;
}

// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSAreaBuildTest, "FS.Area.BuildSizes", FSTest::Flags)
bool FFSAreaBuildTest::RunTest(const FString& Parameters)
{
	FFSAreaDef Def;
	FString Error;
	const FString Json = TEXT(R"JSON({ "name": "sizes",
	  "materials": { "wood": {"color": [0.4,0.3,0.2]} },
	  "objects": [
	    { "name": "Box", "shape": "cube", "pos": [0,0,100], "size": [100,50,200], "mat": "wood" },
	    { "name": "Post", "shape": "cylinder", "pos": [500,0,75], "size": [30,30,150], "mat": "wood" },
	    { "name": "Ball", "shape": "sphere", "pos": [800,0,25], "size": [50,50,50], "mat": "wood" },
	    { "name": "Spike", "shape": "cone", "pos": [900,0,40], "size": [50,50,80], "mat": "wood" },
	    { "name": "Roof", "shape": "prism", "pos": [0,500,300], "size": [400,600,150], "mat": "wood" },
	    { "shape": "cube", "pos": [0,-500,10], "size": [20,20,20], "mat": "wood" },
	    { "shape": "cube", "pos": [0,-600,10], "size": [20,20,20], "mat": "wood" }
	  ],
	  "spawns": [ { "class": "dummy", "name": "Dummy_A", "pos": [300,300,0], "yaw": 0 } ] })JSON");
	if (!FFSAreaDef::Parse(Json, Def, Error)) { AddError(Error); return true; }

	FSTest::FScopedTestWorld TW;
	AFSAreaBuilder* B = TW.World->SpawnActor<AFSAreaBuilder>();
	if (!B) { AddError(TEXT("builder spawn failed")); return true; }
	B->Build(Def);
	AddErrorIfFalse(B->NumSpawnedObjects() == 7, FString::Printf(TEXT("spawned %d objects"), B->NumSpawnedObjects()));

	struct FExpect { const TCHAR* Name; FVector Size; FVector Center; };
	const FExpect Expect[] = {
		{ TEXT("Box"), FVector(100, 50, 200), FVector(0, 0, 100) },
		{ TEXT("Post"), FVector(30, 30, 150), FVector(500, 0, 75) },
		{ TEXT("Ball"), FVector(50, 50, 50), FVector(800, 0, 25) },
		{ TEXT("Spike"), FVector(50, 50, 80), FVector(900, 0, 40) },
		{ TEXT("Roof"), FVector(400, 600, 150), FVector(0, 500, 300) },
	};
	for (const FExpect& E : Expect)
	{
		double H = 0, W = 0, D = 0, X = 0, Y = 0, Z = 0;
		const bool bOk = B->GetObjectNumber(E.Name, TEXT("height"), H) && B->GetObjectNumber(E.Name, TEXT("width"), W)
			&& B->GetObjectNumber(E.Name, TEXT("depth"), D) && B->GetObjectNumber(E.Name, TEXT("x"), X)
			&& B->GetObjectNumber(E.Name, TEXT("y"), Y) && B->GetObjectNumber(E.Name, TEXT("z"), Z);
		AddErrorIfFalse(bOk, FString::Printf(TEXT("%s not measurable"), E.Name));
		const double Tol = 2.0;   // cm (sphere/cylinder bounds are slightly conservative)
		const bool bSize = FMath::Abs(W - E.Size.X) <= Tol && FMath::Abs(D - E.Size.Y) <= Tol && FMath::Abs(H - E.Size.Z) <= Tol;
		const bool bPos = FMath::Abs(X - E.Center.X) <= Tol && FMath::Abs(Y - E.Center.Y) <= Tol && FMath::Abs(Z - E.Center.Z) <= Tol;
		AddErrorIfFalse(bSize && bPos, FString::Printf(TEXT("%s measured size (%.1f, %.1f, %.1f) centre (%.1f, %.1f, %.1f), expected size %s centre %s"),
			E.Name, W, D, H, X, Y, Z, *E.Size.ToString(), *E.Center.ToString()));
	}
	AddErrorIfFalse(B->FindNamedActor(TEXT("Dummy_A")) != nullptr, TEXT("dummy registered"));
	AddErrorIfFalse(Cast<AFSCharacter>(B->FindNamedActor(TEXT("Dummy_A"))) && !Cast<AFSCharacter>(B->FindNamedActor(TEXT("Dummy_A")))->GetController(),
		TEXT("dummy is an unpossessed AFSCharacter"));
	return true;
}

// ---------------------------------------------------------------------------
// R30 (owner 2026-12-13): content-mesh objects. gen_area.py's frozen OBJ_KEYS whitelist only lets
// values ride in `mat`, so a mat that looks like an asset path ("/Game/...") is parsed as a
// StaticMesh override (FSAreaBuilder: FFSAreaObject::Mesh) with the shape mesh as fallback.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSAreaMeshTest, "FS.Area.MeshObject", FSTest::Flags)
bool FFSAreaMeshTest::RunTest(const FString& Parameters)
{
	const FString MeshPath = TEXT("/Game/Meshes/Nature/SM_Bush");
	AddErrorIfFalse(LoadObject<UStaticMesh>(nullptr, *MeshPath) != nullptr,
		TEXT("SM_Bush.uasset missing (run Content/Data/import_nature_pack.py)"));

	FFSAreaDef Def;
	FString Error;
	const FString Json = TEXT(R"JSON({ "name": "mesh",
	  "materials": { "/Game/Meshes/Nature/SM_Bush": {"color": [0.2,0.4,0.15]} },
	  "objects": [
	    { "name": "Bushy", "shape": "sphere", "pos": [0,0,50], "size": [110,110,70], "mat": "/Game/Meshes/Nature/SM_Bush", "collide": false },
	    { "shape": "cube", "pos": [500,0,10], "size": [20,20,20], "mat": "/Game/Meshes/Nature/DoesNotExist", "collide": false }
	  ] })JSON");
	if (!FFSAreaDef::Parse(Json, Def, Error)) { AddError(Error); return true; }
	AddErrorIfFalse(Def.Objects.Num() == 2, FString::Printf(TEXT("objects %d"), Def.Objects.Num()));
	if (Def.Objects.Num() != 2) { return true; }
	AddErrorIfFalse(Def.Objects[0].Mesh == MeshPath, FString::Printf(TEXT("Mesh = '%s'"), *Def.Objects[0].Mesh));
	AddErrorIfFalse(Def.Objects[1].Mesh == TEXT("/Game/Meshes/Nature/DoesNotExist"), TEXT("path mat sets Mesh even when the asset is missing (fallback happens at spawn)"));

	FSTest::FScopedTestWorld TW;
	AFSAreaBuilder* B = TW.World->SpawnActor<AFSAreaBuilder>();
	if (!B) { AddError(TEXT("builder spawn failed")); return true; }
	B->Build(Def);
	// missing-mesh object must fall back to its shape mesh, not vanish
	AddErrorIfFalse(B->NumSpawnedObjects() == 2, FString::Printf(TEXT("spawned %d"), B->NumSpawnedObjects()));
	double H = 0, W = 0, Z = 0;
	const bool bOk = B->GetObjectNumber(TEXT("Bushy"), TEXT("height"), H)
		&& B->GetObjectNumber(TEXT("Bushy"), TEXT("width"), W)
		&& B->GetObjectNumber(TEXT("Bushy"), TEXT("z"), Z);
	AddErrorIfFalse(bOk, TEXT("Bushy not measurable"));
	if (bOk)
	{
		// scaled-from-bounds: size maps to the object's Size within the 2 cm bounds tolerance
		AddErrorIfFalse(FMath::Abs(W - 110.0) <= 2.0 && FMath::Abs(H - 70.0) <= 2.0 && FMath::Abs(Z - 50.0) <= 2.0,
			FString::Printf(TEXT("Bushy w %.1f h %.1f z %.1f, expected 110/70/50"), W, H, Z));
	}
	return true;
}

// ---------------------------------------------------------------------------
// R46 bug fix (top-10 #2): training_yard.py's mesh_mat() registers a mesh-path material key on
// its FIRST caller only, so the right-edge "foliage" bed (0.33,0.40,0.10) silently pinned the
// SM_Bush tint for every mound - lit leaf cards rendered (185,188,105) vs the ref's lit clumps
// (127-150). The generator now registers the key explicitly with the measured dark tint; pin
// the shipped JSON so a regen cannot silently resurrect first-caller-wins.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSAreaBushTintTest, "FS.Area.ShippedBushTint", FSTest::Flags)
bool FFSAreaBushTintTest::RunTest(const FString& Parameters)
{
	FFSAreaDef Yard;
	FString Error;
	if (!FFSAreaDef::LoadFromFile(TEXT("training_yard"), Yard, Error)) { AddError(TEXT("training_yard: ") + Error); return true; }
	const FFSAreaMaterial* Bush = Yard.Materials.Find(TEXT("/Game/Meshes/Nature/SM_Bush"));
	AddErrorIfFalse(Bush != nullptr, TEXT("SM_Bush key missing from shipped materials"));
	if (!Bush) { return true; }
	const FLinearColor Foliage(0.33f, 0.40f, 0.10f, 0.f);
	AddErrorIfFalse(!Bush->Color.Equals(Foliage, 0.005f), TEXT("SM_Bush tint is still the foliage tint (first-caller-wins regression)"));
	// measured lit-clump / lit-pile ratio ~0.55 per channel -> each channel must stay clearly darker
	AddErrorIfFalse(Bush->Color.R < Foliage.R * 0.65f && Bush->Color.G < Foliage.G * 0.65f && Bush->Color.B < Foliage.B * 0.65f,
		FString::Printf(TEXT("SM_Bush tint (%.2f,%.2f,%.2f) not measurably darker than foliage"), Bush->Color.R, Bush->Color.G, Bush->Color.B));
	// R62 (top-10 #2): even at the R46 tint the lit leaf cards read neon paper under the builder's
	// flat BasicShapeMaterial MID, so SM_Bush carries its own foliage instance (/Game/Materials/
	// MI_Bush, assigned by import_nature_pack.py) and this key must stay native: without the flag
	// ApplyMeshMaterials overwrites the mesh slot and the neon cards come back.
	AddErrorIfFalse(Bush->bNative, TEXT("SM_Bush key lost native flag: builder would overwrite MI_Bush"));
	return true;
}

// ---------------------------------------------------------------------------
// R64 (owner addendum C / top-10 #7): the side deck read cool pale grey under the cabin's shadow
// while the ref deck is warm weathered brown. Patch medians ref (107.5,105,102) vs render
// (98,105,107) -> per-channel ratio (1.097,1.0,0.953); arch_wood_deck was rotated warm to
// (0.61,0.47,0.36). Pin it so a regen cannot silently ship the cool tint again.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSAreaDeckTintTest, "FS.Area.ShippedDeckTint", FSTest::Flags)
bool FFSAreaDeckTintTest::RunTest(const FString& Parameters)
{
	FFSAreaDef Yard;
	FString Error;
	if (!FFSAreaDef::LoadFromFile(TEXT("training_yard"), Yard, Error)) { AddError(TEXT("training_yard: ") + Error); return true; }
	const FFSAreaMaterial* Deck = Yard.Materials.Find(TEXT("arch_wood_deck"));
	AddErrorIfFalse(Deck != nullptr, TEXT("arch_wood_deck key missing from shipped materials"));
	if (!Deck) { return true; }
	const FLinearColor Warm(0.61f, 0.47f, 0.36f, 0.f);
	AddErrorIfFalse(!Deck->Color.Equals(Warm, 0.01f),
		FString::Printf(TEXT("arch_wood_deck tint (%.2f,%.2f,%.2f) != R64 warm calibration (0.61,0.47,0.36)"), Deck->Color.R, Deck->Color.G, Deck->Color.B));
	// warm = clearly red-over-blue; the cool-grey regression had B >= R
	AddErrorIfFalse(Deck->Color.R > Deck->Color.B * 1.5f,
		FString::Printf(TEXT("arch_wood_deck tint (%.2f,%.2f,%.2f) is not warm (R must exceed 1.5x B)"), Deck->Color.R, Deck->Color.G, Deck->Color.B));
	return true;
}

// ---------------------------------------------------------------------------
// S9 step 1 (owner 2026-12-13): Tom Hollow, the swappable test fighter. An area spawn may carry
// an optional "mesh" skeletal-mesh override; an empty field (or a bad path) keeps Manny the default.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSAreaSpawnMeshTest, "FS.Area.SpawnMesh", FSTest::Flags)
bool FFSAreaSpawnMeshTest::RunTest(const FString& Parameters)
{
	const TCHAR* TomPath = TEXT("/Game/Characters/TomHollow/TomHollow/SkeletalMeshes/TomHollow.TomHollow");
	USkeletalMesh* Tom = LoadObject<USkeletalMesh>(nullptr, TomPath);
	AddErrorIfFalse(Tom != nullptr, TEXT("TomHollow skeletal mesh missing (run Content/Data/import_tomhollow.py)"));

	// Parse: "mesh" is optional and rides through verbatim.
	const FString Json = TEXT(R"JSON({"spawns":[
	  {"class":"dummy","name":"Tom","pos":[0,0,0],"mesh":"/Game/Characters/TomHollow/TomHollow/SkeletalMeshes/TomHollow"},
	  {"class":"dummy","name":"Default","pos":[100,0,0]}]})JSON");
	FFSAreaDef Def;
	FString Error;
	if (!FFSAreaDef::Parse(Json, Def, Error)) { AddError(TEXT("parse failed: ") + Error); return true; }
	AddErrorIfFalse(Def.Spawns.Num() == 2, FString::Printf(TEXT("spawns %d"), Def.Spawns.Num()));
	if (Def.Spawns.Num() != 2) { return true; }
	AddErrorIfFalse(Def.Spawns[0].Mesh == TEXT("/Game/Characters/TomHollow/TomHollow/SkeletalMeshes/TomHollow"),
		FString::Printf(TEXT("mesh = '%s'"), *Def.Spawns[0].Mesh));
	AddErrorIfFalse(Def.Spawns[1].Mesh.IsEmpty(), TEXT("absent mesh = default fighter"));

	// Bone count sanity (the GLB rig carries its own suffixes, e.g. head.x / spine_03.x - the
	// ReadMe's Manny-retarget note applies to the upstream FBX variant, not this import).
	if (Tom && Tom->GetSkeleton())
	{
		const FReferenceSkeleton& Ref = Tom->GetSkeleton()->GetReferenceSkeleton();
		AddErrorIfFalse(Ref.GetNum() >= 50, FString::Printf(TEXT("bone count %d"), Ref.GetNum()));
	}
	else
	{
		AddError(TEXT("TomHollow has no skeleton"));
	}

	// Builder swaps the spawn mesh in; a missing asset warns and keeps the default.
	FSTest::FScopedTestWorld TW;
	AFSAreaBuilder* B = TW.World->SpawnActor<AFSAreaBuilder>();
	if (!B) { AddError(TEXT("builder spawn failed")); return true; }
	const FString BuildJson = FString::Printf(TEXT(R"JSON({"spawns":[
	  {"class":"dummy","name":"TomSpawn","pos":[0,0,0],"mesh":"%s"},
	  {"class":"dummy","name":"BadSpawn","pos":[200,0,0],"mesh":"/Game/Nope/Missing"}]})JSON"), TomPath);
	if (!FFSAreaDef::Parse(BuildJson, Def, Error)) { AddError(Error); return true; }
	B->Build(Def);
	AFSCharacter* TomChar = Cast<AFSCharacter>(B->FindNamedActor(TEXT("TomSpawn")));
	AddErrorIfFalse(TomChar != nullptr, TEXT("TomSpawn did not spawn"));
	if (TomChar && Tom)
	{
		AddErrorIfFalse(TomChar->GetMesh()->GetSkeletalMeshAsset() == Tom, TEXT("spawn did not swap in TomHollow"));
	}
	AFSCharacter* BadChar = Cast<AFSCharacter>(B->FindNamedActor(TEXT("BadSpawn")));
	AddErrorIfFalse(BadChar != nullptr, TEXT("BadSpawn did not spawn"));
	if (BadChar)
	{
		AddErrorIfFalse(BadChar->GetMesh()->GetSkeletalMeshAsset() != nullptr, TEXT("bad mesh path keeps the default fighter"));
	}
	return true;
}

// ---------------------------------------------------------------------------
// S9 step (2a) (owner 2026-12-13): the Brawler Animations pack (Fab, SainDeveloper) must import as
// one skeletal mesh + 24 fight clips ALL on the same target skeleton - the prerequisite for the
// IK-Retargeter step (2b). Import: Content/Data/import_brawler.py (headless, Interchange pipeline
// stack override; legacy FbxImportUI anim options are ignored by UE 5.9's Interchange routing).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSBrawlerAnimSetTest, "FS.Assets.BrawlerAnimSet", FSTest::Flags)
bool FFSBrawlerAnimSetTest::RunTest(const FString& Parameters)
{
	static const TCHAR* Clips[] = {
		TEXT("Atk_P_1"), TEXT("Atk_P_2"), TEXT("Atk_K_1"), TEXT("Atk_K_2"),
		TEXT("Fight_Idle"), TEXT("Guard_Idle"), TEXT("Guard_Hit"),
		TEXT("Hit_F"), TEXT("Hit_B"), TEXT("Quickstep_F"), TEXT("Quickstep_B"),
		TEXT("Walk_F"), TEXT("Walk_B"), TEXT("Grab_Start"),
		TEXT("Grab_Atk_1_A"), TEXT("Grab_Atk_1_B"), TEXT("Grab_Break_A"), TEXT("Grab_Break_B"),
		TEXT("Grab_Idle_A"), TEXT("Grab_Idle_B"), TEXT("Grab_Throw_A"), TEXT("Grab_Throw_B"),
		TEXT("Grab_Walk_F_A"), TEXT("Grab_Walk_F_B"),
	};
	USkeletalMesh* SkBrawler = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Characters/Brawler/SK_Brawler.SK_Brawler"));
	AddErrorIfFalse(SkBrawler != nullptr, TEXT("SK_Brawler missing (run Content/Data/import_brawler.py)"));
	if (!SkBrawler || !SkBrawler->GetSkeleton())
	{
		AddError(TEXT("SK_Brawler has no skeleton"));
		return true;
	}
	const USkeleton* Skel = SkBrawler->GetSkeleton();
	// Unity/Mixamo-style rig with finger chains + toes + eyes: Hips..Head, 2x(shoulder/upperarm/
	// lowerarm/hand + 15 finger bones + upperleg/lowerleg/foot/toe), eyes - well over 60.
	const int32 BoneCount = Skel->GetReferenceSkeleton().GetNum();
	AddErrorIfFalse(BoneCount >= 60, FString::Printf(TEXT("bone count %d (expected >= 60)"), BoneCount));

	for (const TCHAR* Clip : Clips)
	{
		const FString Path = FString::Printf(TEXT("/Game/Characters/Brawler/Animations/A_%s.A_%s"), Clip, Clip);
		UAnimSequenceBase* Anim = LoadObject<UAnimSequenceBase>(nullptr, *Path);
		if (!AddErrorIfFalse(Anim != nullptr, FString::Printf(TEXT("missing %s"), *Path))) { continue; }
		AddErrorIfFalse(Anim->GetSkeleton() == Skel,
			FString::Printf(TEXT("A_%s not on the shared SK_Brawler skeleton"), Clip));
		AddErrorIfFalse(Anim->GetPlayLength() > KINDA_SMALL_NUMBER,
			FString::Printf(TEXT("A_%s length %.3f"), Clip, Anim->GetPlayLength()));
	}
	return true;
}

// S9 step (2b) part 1 (owner 2026-12-13): the 11 Brawler clips the GAS wiring consumes must exist
// as retargeted copies on Manny's skeleton (Content/Data/import_retarget_brawler.py, headless via
// UE 5.9 IKRig toolsets: AutoGenerateRetargetAssets + RunBatchRetargetWithResults, Mixamo->
// Fortnite Humanoid templates). Playback proof for Manny fighters follows in the GAS step.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSBrawlerRetargetTest, "FS.Assets.BrawlerRetargetManny", FSTest::Flags)
bool FFSBrawlerRetargetTest::RunTest(const FString& Parameters)
{
	static const TCHAR* Clips[] = {
		TEXT("Atk_P_1"), TEXT("Atk_P_2"), TEXT("Atk_K_1"), TEXT("Atk_K_2"),
		TEXT("Guard_Idle"), TEXT("Hit_F"), TEXT("Hit_B"),
		TEXT("Quickstep_F"), TEXT("Quickstep_B"), TEXT("Walk_F"), TEXT("Walk_B"),
	};
	USkeletalMesh* Manny = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"));
	AddErrorIfFalse(Manny != nullptr, TEXT("SKM_Manny_Simple missing"));
	if (!Manny || !Manny->GetSkeleton())
	{
		AddError(TEXT("SKM_Manny_Simple has no skeleton"));
		return true;
	}
	const USkeleton* MannySkel = Manny->GetSkeleton();
	for (const TCHAR* Clip : Clips)
	{
		const FString Path = FString::Printf(TEXT("/Game/Characters/Brawler/Retargeted/A_%s_Manny.A_%s_Manny"), Clip, Clip);
		UAnimSequenceBase* Anim = LoadObject<UAnimSequenceBase>(nullptr, *Path);
		if (!AddErrorIfFalse(Anim != nullptr, FString::Printf(TEXT("missing %s (run Content/Data/import_retarget_brawler.py)"), *Path))) { continue; }
		AddErrorIfFalse(Anim->GetSkeleton() == MannySkel,
			FString::Printf(TEXT("A_%s_Manny not on Manny's skeleton"), Clip));
		AddErrorIfFalse(Anim->GetPlayLength() > KINDA_SMALL_NUMBER,
			FString::Printf(TEXT("A_%s_Manny length %.3f"), Clip, Anim->GetPlayLength()));
	}
	// the retargeter + both IK Rigs must exist so the GAS step can rebuild copies headlessly
	AddErrorIfFalse(LoadObject<UObject>(nullptr, TEXT("/Game/Characters/Brawler/Retarget/RTG_Brawler_to_Manny.RTG_Brawler_to_Manny")) != nullptr,
		TEXT("RTG_Brawler_to_Manny missing"));
	return true;
}

// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSScenarioParseTest, "FS.Scenario.ParseJson", FSTest::Flags)
bool FFSScenarioParseTest::RunTest(const FString& Parameters)
{
	const FString Json = TEXT(R"JSON({ "name": "walk_yard", "area": "farmstead", "timeout": 30, "steps": [
	  {"wait": 1.0},
	  {"teleport": [1,2,3], "yaw": 90},
	  {"look": [45, -10]},
	  {"input": "Move", "value": [0,1], "for": 2.0},
	  {"press": "Jump"}, {"hold": "KiCharge", "for": 1.5},
	  {"ability": "Ability.Dash"},
	  {"camera": "refcam"}, {"camera": {"pos": [1,2,3], "rot": [-20,0,0], "fov": 60}}, {"camera": "player"},
	  {"shot": "refcam"},
	  {"check": "player.speed", "op": ">", "value": 100, "label": "moves"},
	  {"wait_until": "player.grounded", "op": "==", "value": 1, "timeout": 3},
	  {"measure": ["player.height", "object.Cabin_Door.height"]}
	]})JSON");
	FFSScenario S;
	FString Error;
	if (!FFSScenario::Parse(Json, S, Error)) { AddError(TEXT("parse failed: ") + Error); return true; }
	AddErrorIfFalse(S.Name == TEXT("walk_yard") && S.Area == TEXT("farmstead") && FMath::IsNearlyEqual(S.Timeout, 30.f), TEXT("header"));
	using T = FFSScenarioStep::EType;
	const T Types[] = { T::Wait, T::Teleport, T::Look, T::Input, T::Press, T::Hold, T::Ability, T::Camera, T::Camera, T::Camera,
		T::Shot, T::Check, T::WaitUntil, T::Measure };
	AddErrorIfFalse(S.Steps.Num() == UE_ARRAY_COUNT(Types), FString::Printf(TEXT("steps: %d"), S.Steps.Num()));
	if (S.Steps.Num() != UE_ARRAY_COUNT(Types)) { return true; }
	for (int32 i = 0; i < S.Steps.Num(); ++i)
	{
		AddErrorIfFalse(S.Steps[i].Type == Types[i], FString::Printf(TEXT("step %d type %s"), i, *FFSScenarioStep::TypeName(S.Steps[i].Type)));
	}
	AddErrorIfFalse(S.Steps[1].Vec.Equals(FVector(1, 2, 3)) && S.Steps[1].bHasYaw && FMath::IsNearlyEqual(S.Steps[1].Yaw, 90.f), TEXT("teleport"));
	AddErrorIfFalse(FMath::IsNearlyEqual(S.Steps[2].Yaw, 45.f) && FMath::IsNearlyEqual(S.Steps[2].Pitch, -10.f), TEXT("look"));
	AddErrorIfFalse(S.Steps[3].Name == TEXT("Move") && S.Steps[3].VecDims == 2 && FMath::IsNearlyEqual(S.Steps[3].Vec.Y, 1.0)
		&& FMath::IsNearlyEqual(S.Steps[3].Duration, 2.f), TEXT("input"));
	AddErrorIfFalse(S.Steps[5].Name == TEXT("KiCharge") && FMath::IsNearlyEqual(S.Steps[5].Duration, 1.5f), TEXT("hold"));
	AddErrorIfFalse(S.Steps[6].Name == TEXT("Ability.Dash"), TEXT("ability"));
	AddErrorIfFalse(S.Steps[7].Name == TEXT("refcam") && !S.Steps[7].bCameraInline, TEXT("camera by name"));
	AddErrorIfFalse(S.Steps[8].bCameraInline && FMath::IsNearlyEqual(S.Steps[8].Camera.Rot.Pitch, -20.0), TEXT("camera inline"));
	AddErrorIfFalse(S.Steps[11].Key == TEXT("player.speed") && S.Steps[11].Op == TEXT(">") && S.Steps[11].Label == TEXT("moves"), TEXT("check"));
	AddErrorIfFalse(S.Steps[12].Key == TEXT("player.grounded") && FMath::IsNearlyEqual(S.Steps[12].Timeout, 3.f), TEXT("wait_until"));
	AddErrorIfFalse(S.Steps[13].Keys.Num() == 2 && S.Steps[13].Keys[1] == TEXT("object.Cabin_Door.height"), TEXT("measure"));

	FFSScenario Bad;
	AddErrorIfFalse(!FFSScenario::Parse(TEXT(R"({"steps":[{"dance": 1}]})"), Bad, Error), TEXT("unknown step rejected"));
	AddErrorIfFalse(!FFSScenario::Parse(TEXT(R"({"steps":[{"check":"player.speed","op":"~","value":1}]})"), Bad, Error), TEXT("bad op rejected"));
	AddErrorIfFalse(FFSScenario::Compare(2, TEXT(">"), 1) && !FFSScenario::Compare(1, TEXT(">"), 1) && FFSScenario::Compare(1.0004, TEXT("=="), 1)
		&& FFSScenario::Compare(3, TEXT("<="), 3) && FFSScenario::Compare(3, TEXT("!="), 4), TEXT("compare ops"));

	// The shipped smoke scenario must parse too.
	FString Text;
	if (FFileHelper::LoadFileToString(Text, *FFSScenario::ScenarioFilePath(TEXT("smoke"))))
	{
		FFSScenario Smoke;
		AddErrorIfFalse(FFSScenario::Parse(Text, Smoke, Error), TEXT("smoke.json: ") + Error);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSScenarioProjectTest, "FS.Scenario.ProjectToScreen", FSTest::Flags)
bool FFSScenarioProjectTest::RunTest(const FString& Parameters)
{
	// Training Yard refcam (training_yard.py REFCAM): the generator's pinhole model must agree with ours.
	const FVector Cam(-2800, -150, 1000);
	const FRotator Rot(-13, 0, 0);
	const double Aspect = 1344.0 / 756.0;
	double U = 0, V = 0, D = 0;
	// point on the view axis -> screen centre
	const FVector Fwd = Rot.Vector();
	AddErrorIfFalse(FFSScenario::ProjectToScreen(Cam + Fwd * 1000.0, Cam, Rot, 51.0, Aspect, U, V, D), TEXT("axis point in front"));
	AddErrorIfFalse(FMath::IsNearlyEqual(U, 0.5, 1e-4) && FMath::IsNearlyEqual(V, 0.5, 1e-4) && FMath::IsNearlyEqual(D, 1000.0, 1e-2),
		FString::Printf(TEXT("axis point -> (%.4f, %.4f) depth %.2f"), U, V, D));
	// SandRing centre: training_yard.py project() gives (0.776, 0.784)
	AddErrorIfFalse(FFSScenario::ProjectToScreen(FVector(-288.9, 553.7, 2), Cam, Rot, 51.0, Aspect, U, V, D), TEXT("ring in front"));
	AddErrorIfFalse(FMath::IsNearlyEqual(U, 0.776, 0.002) && FMath::IsNearlyEqual(V, 0.784, 0.002),
		FString::Printf(TEXT("ring centre -> (%.4f, %.4f), expected (0.776, 0.784)"), U, V));
	// Cabin_Body: (0.296, 0.527)
	FFSScenario::ProjectToScreen(FVector(649.8, -840, 150), Cam, Rot, 51.0, Aspect, U, V, D);
	AddErrorIfFalse(FMath::IsNearlyEqual(U, 0.296, 0.002) && FMath::IsNearlyEqual(V, 0.527, 0.002),
		FString::Printf(TEXT("cabin -> (%.4f, %.4f), expected (0.296, 0.527)"), U, V));
	// edge of the horizontal fov lands on u = 1; behind the camera is rejected
	const double Half = FMath::DegreesToRadians(25.5);
	FFSScenario::ProjectToScreen(FVector(FMath::Cos(Half), FMath::Sin(Half), 0) * 500.0, FVector::ZeroVector, FRotator::ZeroRotator, 51.0, Aspect, U, V, D);
	AddErrorIfFalse(FMath::IsNearlyEqual(U, 1.0, 1e-4) && FMath::IsNearlyEqual(V, 0.5, 1e-4), FString::Printf(TEXT("fov edge -> u %.4f"), U));
	AddErrorIfFalse(!FFSScenario::ProjectToScreen(Cam - Fwd * 100.0, Cam, Rot, 51.0, Aspect, U, V, D), TEXT("behind camera rejected"));
	return true;
}

// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSScenarioCameraOwnershipTest, "FS.Scenario.CameraOwnership", FSTest::Flags)
bool FFSScenarioCameraOwnershipTest::RunTest(const FString& Parameters)
{
	// A camera step takes camera ownership (bAutoManageActiveCameraTarget=false, view target on the
	// spawned camera); ReleaseCameraOwnership must hand it back so no later scenario inherits a stale
	// camera (round 22). The per-scenario level reload used to mask this.
	FSTest::FScopedTestWorld TW;
	APlayerController* PC = TW.World->SpawnActor<APlayerController>();
	AFSCharacter* C = FSTest::SpawnFighter(TW.World);
	if (!PC || !C) { AddError(TEXT("spawn failed")); return true; }
	PC->SetPawn(C);
	TObjectPtr<ACameraActor> Cam = TW.World->SpawnActor<ACameraActor>();
	PC->bAutoManageActiveCameraTarget = false;
	PC->SetViewTarget(Cam);
	UFSScenarioSubsystem::ReleaseCameraOwnership(PC, Cam);
	AddErrorIfFalse(PC->bAutoManageActiveCameraTarget, TEXT("auto camera management restored"));
	AddErrorIfFalse(PC->GetViewTarget() == C, TEXT("view target restored to the pawn"));
	AddErrorIfFalse(Cam.Get() == nullptr, TEXT("scenario camera reference cleared"));
	// Null PC must not crash and must still clear the camera reference.
	TObjectPtr<ACameraActor> Cam2 = TW.World->SpawnActor<ACameraActor>();
	UFSScenarioSubsystem::ReleaseCameraOwnership(nullptr, Cam2);
	AddErrorIfFalse(Cam2.Get() == nullptr, TEXT("null PC still clears the camera"));
	return true;
}

// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSGasDashTest, "FS.GAS.DashCostsStamina", FSTest::Flags)
bool FFSGasDashTest::RunTest(const FString& Parameters)
{
	FSTest::FScopedTestWorld TW;
	AFSCharacter* C = FSTest::SpawnFighter(TW.World);
	if (!C) { AddError(TEXT("spawn failed")); return true; }
	UAbilitySystemComponent* ASC = C->GetAbilitySystemComponent();
	const UFSAttributeSet* A = ASC ? ASC->GetSet<UFSAttributeSet>() : nullptr;
	if (!A) { AddError(TEXT("no ASC / attribute set")); return true; }
	AddErrorIfFalse(ASC->GetActivatableAbilities().Num() == 4, FString::Printf(TEXT("granted abilities: %d"), ASC->GetActivatableAbilities().Num()));

	const float Before = A->GetStamina();
	const bool bActivated = ASC->TryActivateAbilitiesByTag(FGameplayTagContainer(FFSTags::Dash()));
	AddErrorIfFalse(bActivated, TEXT("dash activates with full stamina"));
	AddErrorIfFalse(FMath::IsNearlyEqual(A->GetStamina(), Before - FSTuning::DashStaminaCost),
		FString::Printf(TEXT("stamina %.1f -> %.1f, expected -%.1f"), Before, A->GetStamina(), FSTuning::DashStaminaCost));
	AddErrorIfFalse(ASC->HasMatchingGameplayTag(FFSTags::StateDashing()), TEXT("State.Dashing while dashing"));
	AddErrorIfFalse(C->GetCharacterMovement()->Velocity.Size() > FSTuning::DashSpeed * 0.5f || C->GetCharacterMovement()->PendingLaunchVelocity.Size() > FSTuning::DashSpeed * 0.5f,
		TEXT("dash launches the character"));
	ASC->CancelAllAbilities();

	ASC->SetNumericAttributeBase(UFSAttributeSet::GetStaminaAttribute(), FSTuning::DashStaminaCost - 5.f);
	const bool bLow = ASC->TryActivateAbilitiesByTag(FGameplayTagContainer(FFSTags::Dash()));
	AddErrorIfFalse(!bLow, TEXT("dash fails without enough stamina"));
	AddErrorIfFalse(FMath::IsNearlyEqual(A->GetStamina(), FSTuning::DashStaminaCost - 5.f), TEXT("failed dash spends nothing"));

	// Ki charge: held ability adds State.Charging and roots the fighter; cancel restores.
	const bool bCharge = ASC->TryActivateAbilitiesByTag(FGameplayTagContainer(FFSTags::KiCharge()));
	AddErrorIfFalse(bCharge && ASC->HasMatchingGameplayTag(FFSTags::StateCharging()), TEXT("ki charge active"));
	AddErrorIfFalse(FMath::IsNearlyZero(C->GetCharacterMovement()->MaxWalkSpeed), TEXT("rooted while charging"));
	FGameplayTagContainer KiTags(FFSTags::KiCharge());
	ASC->CancelAbilities(&KiTags);
	AddErrorIfFalse(!ASC->HasMatchingGameplayTag(FFSTags::StateCharging()), TEXT("charge ends on cancel"));
	AddErrorIfFalse(FMath::IsNearlyEqual(C->GetCharacterMovement()->MaxWalkSpeed, FSTuning::WalkSpeed), TEXT("walk speed restored"));

	// Attacking out of a charge interrupts it.
	ASC->TryActivateAbilitiesByTag(FGameplayTagContainer(FFSTags::KiCharge()));
	const bool bAttackFromCharge = ASC->TryActivateAbilitiesByTag(FGameplayTagContainer(FFSTags::MeleeLight()));
	AddErrorIfFalse(bAttackFromCharge, TEXT("light attack activates while charging"));
	AddErrorIfFalse(!ASC->HasMatchingGameplayTag(FFSTags::StateCharging()), TEXT("attack cancels the ki charge"));
	AddErrorIfFalse(FMath::IsNearlyEqual(C->GetCharacterMovement()->MaxWalkSpeed, FSTuning::WalkSpeed), TEXT("walk speed restored after attack-cancel"));
	return true;
}

// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSGasDamageTest, "FS.GAS.DamageReducesHealth", FSTest::Flags)
bool FFSGasDamageTest::RunTest(const FString& Parameters)
{
	FSTest::FScopedTestWorld TW;
	AFSCharacter* Attacker = FSTest::SpawnFighter(TW.World, FVector(0, 0, 200));
	AFSCharacter* Victim = FSTest::SpawnFighter(TW.World, FVector(100, 0, 200));
	if (!Attacker || !Victim) { AddError(TEXT("spawn failed")); return true; }
	UAbilitySystemComponent* Src = Attacker->GetAbilitySystemComponent();
	UAbilitySystemComponent* Dst = Victim->GetAbilitySystemComponent();
	const UFSAttributeSet* VA = Dst->GetSet<UFSAttributeSet>();
	if (!VA) { AddError(TEXT("no attribute set")); return true; }

	FGameplayEffectSpecHandle Spec = Src->MakeOutgoingSpec(UFSGE_Damage::StaticClass(), 1.f, Src->MakeEffectContext());
	Spec.Data->SetSetByCallerMagnitude(FFSTags::DataDamage(), -FSTuning::LightDamage);
	Src->ApplyGameplayEffectSpecToTarget(*Spec.Data.Get(), Dst);
	AddErrorIfFalse(FMath::IsNearlyEqual(VA->GetHealth(), FSTuning::MaxHealth - FSTuning::LightDamage),
		FString::Printf(TEXT("health after one hit %.1f"), VA->GetHealth()));

	FGameplayEffectSpecHandle Big = Src->MakeOutgoingSpec(UFSGE_Damage::StaticClass(), 1.f, Src->MakeEffectContext());
	Big.Data->SetSetByCallerMagnitude(FFSTags::DataDamage(), -10.f * FSTuning::MaxHealth);
	Src->ApplyGameplayEffectSpecToTarget(*Big.Data.Get(), Dst);
	AddErrorIfFalse(FMath::IsNearlyZero(VA->GetHealth()), FString::Printf(TEXT("health clamps at 0, got %.1f"), VA->GetHealth()));

	// Light attack through GAS: victim in front of the attacker (attacker faces +X) is hit.
	Dst->SetNumericAttributeBase(UFSAttributeSet::GetHealthAttribute(), FSTuning::MaxHealth);
	const bool bAttack = Src->TryActivateAbilitiesByTag(FGameplayTagContainer(FFSTags::MeleeLight()));
	AddErrorIfFalse(bAttack, TEXT("light attack activates"));
	AddErrorIfFalse(Src->HasMatchingGameplayTag(FFSTags::StateAttacking()), TEXT("State.Attacking during the swing"));
	AddErrorIfFalse(FMath::IsNearlyEqual(VA->GetHealth(), FSTuning::MaxHealth - FSTuning::LightDamage),
		FString::Printf(TEXT("light attack damage: health %.1f"), VA->GetHealth()));
	double Dealt = 0, Taken = 0, Combo = 0;
	Attacker->GetDebugNumber(TEXT("hits_dealt"), Dealt);
	Victim->GetDebugNumber(TEXT("hits_taken"), Taken);
	Attacker->GetDebugNumber(TEXT("combo"), Combo);
	AddErrorIfFalse(Dealt == 1 && Taken == 1 && Combo == 1, FString::Printf(TEXT("hits dealt %g taken %g combo %g"), Dealt, Taken, Combo));
	double TagAttacking = 0;
	Attacker->GetDebugNumber(TEXT("tag.State.Attacking"), TagAttacking);
	AddErrorIfFalse(TagAttacking == 1, TEXT("debug tag.State.Attacking"));

	// A second press during the swing chains the string (combo 2, second hit lands).
	const bool bSecond = Src->TryActivateAbilitiesByTag(FGameplayTagContainer(FFSTags::MeleeLight()));
	AddErrorIfFalse(bSecond, TEXT("second light attack activates during the swing"));
	Attacker->GetDebugNumber(TEXT("hits_dealt"), Dealt);
	Attacker->GetDebugNumber(TEXT("combo"), Combo);
	AddErrorIfFalse(Dealt == 2 && Combo == 2, FString::Printf(TEXT("after 2nd press: hits dealt %g combo %g"), Dealt, Combo));
	return true;
}

// ---------------------------------------------------------------------------
// S9 step (2b) part 2 (owner 2026-12-13): the retargeted Brawler clips (A_<Clip>_Manny) are wired
// into the GAS abilities DATA-DRIVEN - Content/Data/AbilityAnims.json binds Ability.Melee.Light to
// a combo and Ability.Dash to one clip; AFSCharacter plays them through the DefaultSlot montage and
// counts plays so scenarios can assert "the montage ran" (debug key anim.<Name>).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSGasAnimWiringTest, "FS.GAS.AnimWiring", FSTest::Flags)
bool FFSGasAnimWiringTest::RunTest(const FString& Parameters)
{
	USkeletalMesh* Manny = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"));
	if (!Manny || !Manny->GetSkeleton()) { AddError(TEXT("Manny skeleton missing")); return true; }
	const USkeleton* MannySkel = Manny->GetSkeleton();

	auto CheckClip = [this, MannySkel](UAnimSequenceBase* Anim, const TCHAR* What)
	{
		if (!AddErrorIfFalse(Anim != nullptr, FString::Printf(TEXT("%s: no clip bound (AbilityAnims.json?)"), What))) { return; }
		AddErrorIfFalse(Anim->GetSkeleton() == MannySkel, FString::Printf(TEXT("%s: %s not on Manny's skeleton"), What, *Anim->GetName()));
		AddErrorIfFalse(Anim->GetPlayLength() > KINDA_SMALL_NUMBER, FString::Printf(TEXT("%s: %s length %.3f"), What, *Anim->GetName(), Anim->GetPlayLength()));
	};

	FSTest::FScopedTestWorld TW;
	AFSCharacter* C = FSTest::SpawnFighter(TW.World);
	if (!C) { AddError(TEXT("spawn failed")); return true; }
	UAbilitySystemComponent* ASC = C->GetAbilitySystemComponent();
	if (!ASC) { AddError(TEXT("no ASC")); return true; }

	// The bindings resolve to real retargeted assets.
	for (int32 i = 0; i < FSTuning::LightComboLength; ++i)
	{
		CheckClip(C->GetAttackAnim(i), *FString::Printf(TEXT("combo hit %d"), i));
	}
	CheckClip(C->GetDashAnim(), TEXT("dash"));

	// Playing the abilities plays (and counts) the bound clips.
	auto CountOf = [C](const UAnimSequenceBase* Anim)
	{
		double N = -1;
		C->GetDebugNumber(FString::Printf(TEXT("anim.%s"), *Anim->GetName()), N);
		return N;
	};
	ASC->TryActivateAbilitiesByTag(FGameplayTagContainer(FFSTags::MeleeLight()));
	UAnimSequenceBase* First = C->GetAttackAnim(0);
	AddErrorIfFalse(CountOf(First) == 1, FString::Printf(TEXT("combo hit 1 played %s x%g"), *First->GetName(), CountOf(First)));
	const bool bSecond = ASC->TryActivateAbilitiesByTag(FGameplayTagContainer(FFSTags::MeleeLight()));
	UAnimSequenceBase* Second = C->GetAttackAnim(1);
	AddErrorIfFalse(bSecond && CountOf(Second) == 1,
		FString::Printf(TEXT("combo hit 2 played %s x%g"), *Second->GetName(), CountOf(Second)));
	ASC->TryActivateAbilitiesByTag(FGameplayTagContainer(FFSTags::Dash()));
	const UAnimSequenceBase* Dash = C->GetDashAnim();
	AddErrorIfFalse(CountOf(Dash) >= 1, FString::Printf(TEXT("dash played %s x%g"), *Dash->GetName(), CountOf(Dash)));
	return true;
}

// ---------------------------------------------------------------------------
// S9 step (2c) part 1: a landed LightAttack makes the VICTIM play the retargeted react clip
// (AbilityAnims.json "reactions") - Hit_F when the attacker stands where the victim faces,
// Hit_B otherwise.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSGasHitReactionTest, "FS.GAS.HitReaction", FSTest::Flags)
bool FFSGasHitReactionTest::RunTest(const FString& Parameters)
{
	USkeletalMesh* Manny = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"));
	const USkeleton* MannySkel = Manny ? Manny->GetSkeleton() : nullptr;

	FSTest::FScopedTestWorld TW;
	auto CountOf = [](const AFSCharacter* C, const TCHAR* Name)
	{
		double N = -1;
		C->GetDebugNumber(FString::Printf(TEXT("anim.%s"), Name), N);
		return N;
	};
	auto CheckBinding = [this, MannySkel](const UAnimSequenceBase* Anim, const TCHAR* What)
	{
		if (!AddErrorIfFalse(Anim != nullptr, FString::Printf(TEXT("%s: no clip bound (AbilityAnims.json reactions?)"), What))) { return; }
		AddErrorIfFalse(Anim->GetSkeleton() == MannySkel, FString::Printf(TEXT("%s: %s not on Manny's skeleton"), What, *Anim->GetName()));
		AddErrorIfFalse(Anim->GetPlayLength() > KINDA_SMALL_NUMBER, FString::Printf(TEXT("%s: %s length %.3f"), What, *Anim->GetName(), Anim->GetPlayLength()));
	};

	AFSCharacter* Front = FSTest::SpawnFighter(TW.World, FVector(0, 0, 200));
	AFSCharacter* FrontVictim = FSTest::SpawnFighter(TW.World, FVector(100, 0, 200));
	AFSCharacter* Back = FSTest::SpawnFighter(TW.World, FVector(0, 0, 400));
	AFSCharacter* BackVictim = FSTest::SpawnFighter(TW.World, FVector(100, 0, 400));
	if (!Front || !FrontVictim || !Back || !BackVictim) { AddError(TEXT("spawn failed")); return true; }
	// Both attackers face +X (spawn default). FrontVictim faces -X (yaw 180) so the attacker stands
	// where she faces; BackVictim keeps +X so the attacker hits her BACK.
	FrontVictim->SetActorRotation(FRotator(0.f, 180.f, 0.f));

	CheckBinding(Front->GetHitReactionAnim(true), TEXT("hit_front"));
	CheckBinding(Back->GetHitReactionAnim(false), TEXT("hit_back"));
	const UAnimSequenceBase* FrontClip = Front->GetHitReactionAnim(true);
	const UAnimSequenceBase* BackClip = Back->GetHitReactionAnim(false);
	AddErrorIfFalse(FrontClip && BackClip && FrontClip != BackClip, TEXT("front and back react clips differ"));

	Front->GetAbilitySystemComponent()->TryActivateAbilitiesByTag(FGameplayTagContainer(FFSTags::MeleeLight()));
	double Taken = 0;
	FrontVictim->GetDebugNumber(TEXT("hits_taken"), Taken);
	AddErrorIfFalse(Taken == 1, FString::Printf(TEXT("front victim took %g hits"), Taken));
	AddErrorIfFalse(CountOf(FrontVictim, TEXT("A_Hit_F_Manny")) == 1 && CountOf(FrontVictim, TEXT("A_Hit_B_Manny")) == 0,
		TEXT("front hit plays Hit_F once and no Hit_B"));
	AddErrorIfFalse(Front->GetDebugNumber(TEXT("hits_dealt"), Taken) && Taken == 1, TEXT("front attacker dealt 1"));

	Back->GetAbilitySystemComponent()->TryActivateAbilitiesByTag(FGameplayTagContainer(FFSTags::MeleeLight()));
	AddErrorIfFalse(CountOf(BackVictim, TEXT("A_Hit_B_Manny")) == 1 && CountOf(BackVictim, TEXT("A_Hit_F_Manny")) == 0,
		TEXT("back hit plays Hit_B once and no Hit_F"));
	return true;
}

// ---------------------------------------------------------------------------
// S9 step (2c) part 2: the Guard stance ability plays the retargeted Guard_Idle clip
// (AbilityAnims.json "Ability.Guard") and DriveLocomotionAnim layers the walk cycles
// ("locomotion") while the fighter moves on the ground - forward vs backward relative
// to the view, restarted only when the direction flips.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSGasGuardWalkTest, "FS.GAS.GuardWalk", FSTest::Flags)
bool FFSGasGuardWalkTest::RunTest(const FString& Parameters)
{
	USkeletalMesh* Manny = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"));
	const USkeleton* MannySkel = Manny ? Manny->GetSkeleton() : nullptr;

	FSTest::FScopedTestWorld TW;
	AFSCharacter* C = FSTest::SpawnFighter(TW.World);
	if (!C) { AddError(TEXT("spawn failed")); return true; }
	auto CountOf = [C](const TCHAR* Name)
	{
		double N = -1;
		C->GetDebugNumber(FString::Printf(TEXT("anim.%s"), Name), N);
		return N;
	};
	auto CheckBinding = [this, MannySkel](const UAnimSequenceBase* Anim, const TCHAR* What)
	{
		if (!AddErrorIfFalse(Anim != nullptr, FString::Printf(TEXT("%s: no clip bound (AbilityAnims.json?)"), What))) { return false; }
		AddErrorIfFalse(Anim->GetSkeleton() == MannySkel, FString::Printf(TEXT("%s: %s not on Manny's skeleton"), What, *Anim->GetName()));
		AddErrorIfFalse(Anim->GetPlayLength() > KINDA_SMALL_NUMBER, FString::Printf(TEXT("%s: %s length %.3f"), What, *Anim->GetName(), Anim->GetPlayLength()));
		return true;
	};

	// Bindings resolve to real retargeted assets; the two walk cycles differ.
	if (!CheckBinding(C->GetGuardAnim(), TEXT("guard"))
		|| !CheckBinding(C->GetWalkAnim(false), TEXT("walk_forward"))
		|| !CheckBinding(C->GetWalkAnim(true), TEXT("walk_back"))) { return true; }
	AddErrorIfFalse(C->GetWalkAnim(false) != C->GetWalkAnim(true), TEXT("forward and backward walk clips differ"));

	// The Guard ability plays (and counts) the stance clip.
	C->GetAbilitySystemComponent()->TryActivateAbilitiesByTag(FGameplayTagContainer(FFSTags::Guard()));
	AddErrorIfFalse(CountOf(TEXT("A_Guard_Idle_Manny")) == 1,
		FString::Printf(TEXT("guard played A_Guard_Idle_Manny x%g"), CountOf(TEXT("A_Guard_Idle_Manny"))));

	// Walking forward plays Walk_F once and does not restart it every frame; flipping direction plays Walk_B.
	// (Set velocity + mode directly: LaunchCharacter only queues PendingLaunchVelocity until physics ticks.)
	auto SetGroundVel = [C](const FVector& V)
	{
		C->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
		C->GetCharacterMovement()->Velocity = V;
	};
	SetGroundVel(FVector(FSTuning::WalkSpeed, 0.f, 0.f));
	C->DriveLocomotionAnim();
	C->DriveLocomotionAnim();
	AddErrorIfFalse(CountOf(TEXT("A_Walk_F_Manny")) == 1,
		FString::Printf(TEXT("forward walk played A_Walk_F_Manny x%g"), CountOf(TEXT("A_Walk_F_Manny"))));
	AddErrorIfFalse(CountOf(TEXT("A_Walk_B_Manny")) == 0, TEXT("no backward clip while walking forward"));
	SetGroundVel(FVector(-FSTuning::WalkSpeed, 0.f, 0.f));
	C->DriveLocomotionAnim();
	AddErrorIfFalse(CountOf(TEXT("A_Walk_B_Manny")) == 1,
		FString::Printf(TEXT("backward walk played A_Walk_B_Manny x%g"), CountOf(TEXT("A_Walk_B_Manny"))));
	return true;
}

// ---------------------------------------------------------------------------
#if WITH_DEV_AUTOMATION_TESTS
namespace FSTextureTest
{
	struct FView { const uint8* Base = nullptr; int32 SizeX = 0, SizeY = 0, Bpp = 0; };   // slice-0 pixels, contiguous rows
	inline const uint8* Pixel(const FView& V, int32 X, int32 Y) { return V.Base + Y * V.SizeX * V.Bpp + X * V.Bpp; }
	/** Mean per-channel abs difference between column (or row) A and column (or row) B. */
	inline double Diff(const FView& V, int32 A, int32 B, bool bColumn)
	{
		int64 Sum = 0;
		const int32 N = bColumn ? V.SizeY : V.SizeX;
		for (int32 i = 0; i < N; ++i)
		{
			const uint8* P = bColumn ? Pixel(V, A, i) : Pixel(V, i, A);
			const uint8* Q = bColumn ? Pixel(V, B, i) : Pixel(V, i, B);
			for (int32 c = 0; c < 3; ++c) { Sum += FMath::Abs(static_cast<int32>(P[c]) - Q[c]); }
		}
		return static_cast<double>(Sum) / (N * 3);
	}
}
#endif
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSTextureTilingTest, "FS.Textures.TilingPngs", FSTest::Flags)
bool FFSTextureTilingTest::RunTest(const FString& Parameters)
{
	// Content/Data/gen_textures.py (fix_plan.md S8 step 1) writes seamless 1024x1024 albedo PNGs.
	// Hard features are phase-shifted off the tile edge, so the wrap seam must be no rougher than the
	// interior rows/columns; a clipped (non-tiling) generator shows up as a big seam jump instead.
	// R26: the same checks now cover EVERY Content/Textures/T_*.png (the downloaded CC0 scans too), plus the
	// 8-bit format FSAreaBuilder's runtime loader requires (a 16-bit PNG silently falls back to flat colour), and
	// every "texture" an area JSON material names must be one of these files (a typo also falls back silently).
	using namespace FSTextureTest;
	const FString TexDir = FPaths::ConvertRelativePathToFull(FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Textures")));
	TArray<FString> Names = { TEXT("T_Wood"), TEXT("T_Shingle"), TEXT("T_Grass"), TEXT("T_Stone") };   // gen_textures.py outputs
	{
		TArray<FString> Found;
		IFileManager::Get().FindFiles(Found, *FPaths::Combine(TexDir, TEXT("T_*.png")), true, false);
		for (const FString& F : Found) { Names.AddUnique(FPaths::GetBaseFilename(F)); }
	}
	{
		const FString AreaDir = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Data/Areas"));
		TArray<FString> Areas;
		IFileManager::Get().FindFiles(Areas, *FPaths::Combine(AreaDir, TEXT("*.json")), true, false);
		int32 Referenced = 0;
		for (const FString& A : Areas)
		{
			FString Text;
			TSharedPtr<FJsonObject> Root;
			const bool bParsed = FFileHelper::LoadFileToString(Text, *FPaths::Combine(AreaDir, A))
				&& FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) && Root.IsValid();
			AddErrorIfFalse(bParsed, FString::Printf(TEXT("area %s did not parse"), *A));
			const TSharedPtr<FJsonObject>* Mats = nullptr;
			if (!bParsed || !Root->TryGetObjectField(TEXT("materials"), Mats)) { continue; }
			for (const TPair<FString, TSharedPtr<FJsonValue>>& M : (*Mats)->Values)
			{
				const TSharedPtr<FJsonObject>* MatObj = nullptr;
				FString Tex;
				if (!M.Value.IsValid() || !M.Value->TryGetObject(MatObj)) { continue; }
				// R67: normal_texture / roughness_texture name the same T_*.png pool as "texture".
				for (const TCHAR* Field : { TEXT("texture"), TEXT("normal_texture"), TEXT("roughness_texture") })
				{
					if ((*MatObj)->TryGetStringField(Field, Tex))
					{
						if (FCString::Stricmp(TEXT("texture"), Field) == 0) { ++Referenced; }						AddErrorIfFalse(Names.Contains(Tex), FString::Printf(TEXT("area %s material '%s' names %s '%s' but %s/%s.png does not exist"), *A, *M.Key, Field, *Tex, *TexDir, *Tex));
					}
				}
			}
		}
		AddInfo(FString::Printf(TEXT("%d area materials reference a texture; %d T_*.png checked"), Referenced, Names.Num()));
	}
	for (const FString& NameStr : Names)
	{
		const TCHAR* Name = *NameStr;
		const FString Path = FPaths::Combine(TexDir, NameStr) + TEXT(".png");
		FImage Img;
		if (!FImageUtils::LoadImage(*Path, Img)) { AddError(FString::Printf(TEXT("load failed: %s"), *Path)); continue; }
		AddErrorIfFalse(Img.Format == ERawImageFormat::BGRA8 && Img.NumSlices == 1,
			FString::Printf(TEXT("%s must be an 8-bit RGB(A) PNG for FSAreaBuilder (format %d) - re-save 16-bit downloads as 8-bit"), Name, static_cast<int32>(Img.Format)));
		if (Img.Format != ERawImageFormat::BGRA8) { continue; }
		AddErrorIfFalse(Img.SizeX == 1024 && Img.SizeY == 1024,
			FString::Printf(TEXT("%s size %dx%d, expected 1024x1024"), Name, Img.SizeX, Img.SizeY));
		if (Img.SizeX != 1024 || Img.SizeY != 1024) { continue; }
		const FView V{ Img.RawData.GetData(), Img.SizeX, Img.SizeY, static_cast<int32>(Img.RawData.Num() / (Img.SizeX * Img.SizeY)) };
		double MaxAdj = 0.0, SumSq = 0.0;
		for (int32 i = 0; i < 1023; ++i) { MaxAdj = FMath::Max(FMath::Max(MaxAdj, Diff(V, i, i + 1, true)), Diff(V, i, i + 1, false)); }
		for (int32 y = 0; y < 1024; ++y)
		{
			for (int32 x = 0; x < 1024; ++x)
			{
				const uint8* P = Pixel(V, x, y);
				for (int32 c = 0; c < 3; ++c) { const double D = P[c] - 128.0; SumSq += D * D; }
			}
		}
		const double Std = FMath::Sqrt(SumSq / (1024.0 * 1024 * 3));
		AddErrorIfFalse(Std > 5.0, FString::Printf(TEXT("%s looks flat (std %.1f)"), Name, Std));
		const double ColWrap = Diff(V, 0, 1023, true);   // column W-1 vs column 0 = the wrap seam
		const double RowWrap = Diff(V, 0, 1023, false);
		const double Tol = FMath::Max(15.0, 4.0 * MaxAdj);
		AddErrorIfFalse(ColWrap <= Tol && RowWrap <= Tol,
			FString::Printf(TEXT("%s seam not tiling: col %.2f row %.2f > tol %.2f (max adjacent %.2f)"), Name, ColWrap, RowWrap, Tol, MaxAdj));
		AddInfo(FString::Printf(TEXT("%s: wrap col %.2f row %.2f, max adjacent %.2f, std %.1f"), Name, ColWrap, RowWrap, MaxAdj, Std));
	}
	return true;
}

// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSWearPatchWarmTest, "FS.Textures.WearPatchWarm", FSTest::Flags)
bool FFSWearPatchWarmTest::RunTest(const FString& Parameters)
{
	// R57 bug (top-10 #2): the R52 wear patches rendered pink-mauve because T_MudLeaves mixed warm
	// soil with GREEN weeds, forcing FSAreaBuilder's Tint = color / mean to boost B 3.6x against R
	// 1.87x - every pixel left the warm range. Content/Data/fix_mudleaves.py dried the weeds to the
	// soil brown. This test pins the fix on the real files: with the area JSON's wear_dirt colour,
	// virtually EVERY texture pixel must render warm (R > G > B), not just the mean.
	auto ToLinear = [](float C) { return C <= 0.040408f ? C / 12.92f : FMath::Pow((C + 0.055f) / 1.055f, 2.4f); };
	auto ToSrgb = [](float C) { return C <= 0.0031308f ? 12.92f * C : 1.055f * FMath::Pow(C, 1.0f / 2.4f) - 0.055f; };
	const FString AreaPath = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Data/Areas/training_yard.json"));
	FString Text;
	TSharedPtr<FJsonObject> Root;
	AddErrorIfFalse(FFileHelper::LoadFileToString(Text, *AreaPath)
		&& FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) && Root.IsValid(),
		FString::Printf(TEXT("%s did not parse"), *AreaPath));
	if (!Root.IsValid()) { return true; }
	const TSharedPtr<FJsonObject>* Mats = nullptr;
	AddErrorIfFalse(Root->TryGetObjectField(TEXT("materials"), Mats), "no materials object");
	const TSharedPtr<FJsonObject>* Mat = nullptr;
	AddErrorIfFalse(Mats && (*Mats)->TryGetObjectField(TEXT("wear_dirt"), Mat), "no wear_dirt material");
	if (!Mat || !Mat->IsValid()) { return true; }
	TArray<double> Color;
	{
		const TArray<TSharedPtr<FJsonValue>>* ColorArr = nullptr;
		if ((*Mat)->TryGetArrayField(TEXT("color"), ColorArr))
		{
			for (const TSharedPtr<FJsonValue>& V : *ColorArr)
			{
				double D = 0.0;
				V->TryGetNumber(D);
				Color.Add(D);
			}
		}
	}
	AddErrorIfFalse(Color.Num() == 3, "wear_dirt.color missing");
	FString TexName;
	AddErrorIfFalse((*Mat)->TryGetStringField(TEXT("texture"), TexName) && !TexName.IsEmpty(), "wear_dirt.texture missing");
	FString TexPath = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Textures"), TexName) + TEXT(".png");
	FImage Img;
	if (!AddErrorIfFalse(FImageUtils::LoadImage(*TexPath, Img) && Img.Format == ERawImageFormat::BGRA8,
		FString::Printf(TEXT("%s not loadable as 8-bit RGB"), *TexPath))) { return true; }
	// FSAreaBuilder::TextureTint: per-channel target/mean in linear light (clamped 0..8).
	FLinearColor Sum = FLinearColor::Black;
	const int32 N = Img.SizeX * Img.SizeY;
	const FColor* Src = reinterpret_cast<const FColor*>(Img.RawData.GetData());
	for (int32 i = 0; i < N; ++i)
	{
		Sum.R += ToLinear(Src[i].R / 255.f); Sum.G += ToLinear(Src[i].G / 255.f); Sum.B += ToLinear(Src[i].B / 255.f);
	}
	FLinearColor Mean(Sum.R / N, Sum.G / N, Sum.B / N);
	FLinearColor Tint(
		Mean.R < 1e-3f ? 1.f : FMath::Clamp(Color[0] / Mean.R, 0.f, 8.f),
		Mean.G < 1e-3f ? 1.f : FMath::Clamp(Color[1] / Mean.G, 0.f, 8.f),
		Mean.B < 1e-3f ? 1.f : FMath::Clamp(Color[2] / Mean.B, 0.f, 8.f));
	AddInfo(FString::Printf(TEXT("wear_dirt tint (%.2f, %.2f, %.2f) from mean (%.4f, %.4f, %.4f)"), Tint.R, Tint.G, Tint.B, Mean.R, Mean.G, Mean.B));
	// Every sampled pixel must render warm: sRGB R > G > B. (Green weeds under the old texture
	// rendered G > R; ~45% of the old scan failed this, the dried scan must pass ~100%.)
	int32 Warm = 0, Total = 0;
	for (int32 y = 0; y < Img.SizeY; y += 4)
	{
		for (int32 x = 0; x < Img.SizeX; x += 4)
		{
			const FColor& Px = Src[y * Img.SizeX + x];
			const float R = ToSrgb(ToLinear(Px.R / 255.f) * Tint.R);
			const float G = ToSrgb(ToLinear(Px.G / 255.f) * Tint.G);
			const float B = ToSrgb(ToLinear(Px.B / 255.f) * Tint.B);
			++Total;
			Warm += (R > G && G > B) ? 1 : 0;
		}
	}
	const double Fraction = static_cast<double>(Warm) / Total;
	AddErrorIfFalse(Fraction >= 0.98,
		FString::Printf(TEXT("wear patch texture renders cool on %.0f%% of pixels (warm %.0f%%) - re-run Content/Data/fix_mudleaves.py"), 100.0 * (1.0 - Fraction), 100.0 * Fraction));
	AddInfo(FString::Printf(TEXT("%s: %.1f%% of pixels render warm under the wear_dirt tint"), *TexName, 100.0 * Fraction));
	return true;
}

// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSTexturedMaterialTest, "FS.Assets.TexturedMaterial", FSTest::Flags)
bool FFSTexturedMaterialTest::RunTest(const FString& Parameters)
{
	// Content/Data/make_textured_material.py (fix_plan.md S8 step 2) generates /Game/Materials/M_FS_Textured:
	// triplanar world-scale tiling. FSAreaBuilder (step 3) will feed it through dynamic instances, so this
	// test pins the parameter contract the builder relies on (names must match exactly or Set* is a no-op).
	const TCHAR* Path = TEXT("/Game/Materials/M_FS_Textured.M_FS_Textured");
	UMaterial* Mat = LoadObject<UMaterial>(nullptr, Path);
	AddErrorIfFalse(Mat != nullptr, FString::Printf(TEXT("failed to load %s (run Content/Data/make_textured_material.py)"), Path));
	if (!Mat) { return true; }

	auto Collect = [this, Mat](auto UMaterial::* Getter, const TCHAR* Kind, TArray<FString>& Out)
	{
		TArray<FMaterialParameterInfo> Infos;
		TArray<FGuid> Ids;
		(Mat->*Getter)(Infos, Ids);
		for (const FMaterialParameterInfo& I : Infos) { Out.Add(I.Name.ToString()); }
		AddInfo(FString::Printf(TEXT("M_FS_Textured %s params: %s"), Kind, *FString::Join(Out, TEXT(", "))));
	};
	TArray<FString> Vectors, Scalars, Textures;
	Collect(&UMaterial::GetAllVectorParameterInfo, TEXT("vector"), Vectors);
	Collect(&UMaterial::GetAllScalarParameterInfo, TEXT("scalar"), Scalars);
	Collect(&UMaterial::GetAllTextureParameterInfo, TEXT("texture"), Textures);
	AddErrorIfFalse(Vectors.Contains(TEXT("Tint")), TEXT("no vector parameter 'Tint'"));
	AddErrorIfFalse(Scalars.Contains(TEXT("TileSize")) && Scalars.Contains(TEXT("Roughness")), TEXT("missing scalar 'TileSize'/'Roughness'"));
	AddErrorIfFalse(Textures.Contains(TEXT("BaseTexture")), TEXT("no texture parameter 'BaseTexture'"));
	// R67 (owner modernisation item 1): optional PBR maps - NormalTexture/RoughnessTexture sampled with the
	// albedo's triplanar UVs; NormalStrength/RoughnessMix scalar the flat fallbacks (default 0).
	AddErrorIfFalse(Textures.Contains(TEXT("NormalTexture")) && Textures.Contains(TEXT("RoughnessTexture")),
		TEXT("missing texture parameter 'NormalTexture'/'RoughnessTexture' (rerun make_textured_material.py)"));
	AddErrorIfFalse(Scalars.Contains(TEXT("NormalStrength")) && Scalars.Contains(TEXT("RoughnessMix")),
		TEXT("missing scalar 'NormalStrength'/'RoughnessMix'"));

	// The step-(3) contract: a dynamic instance can bind all three parameter kinds and read the scalars back.
	UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Mat, GetTransientPackage());
	AddErrorIfFalse(MID != nullptr, TEXT("MID creation failed"));
	if (!MID) { return true; }
	MID->SetVectorParameterValue(TEXT("Tint"), FLinearColor(0.4f, 0.3f, 0.2f, 1.f));
	MID->SetScalarParameterValue(TEXT("TileSize"), 150.f);
	MID->SetScalarParameterValue(TEXT("Roughness"), 0.7f);
	MID->SetScalarParameterValue(TEXT("NormalStrength"), 1.f);
	MID->SetScalarParameterValue(TEXT("RoughnessMix"), 1.f);
	FLinearColor Tint;
	AddErrorIfFalse(MID->GetVectorParameterValue(FHashedMaterialParameterInfo(TEXT("Tint")), Tint)
		&& FMath::IsNearlyEqual(Tint.R, 0.4f) && FMath::IsNearlyEqual(Tint.G, 0.3f), TEXT("Tint did not round-trip"));
	float TileSize = 0.f, Roughness = 0.f;
	AddErrorIfFalse(MID->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("TileSize")), TileSize)
		&& FMath::IsNearlyEqual(TileSize, 150.f), TEXT("TileSize did not round-trip"));
	AddErrorIfFalse(MID->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("Roughness")), Roughness)
		&& FMath::IsNearlyEqual(Roughness, 0.7f), TEXT("Roughness did not round-trip"));
	float NStr = 0.f, RMix = 0.f;
	AddErrorIfFalse(MID->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("NormalStrength")), NStr)
		&& FMath::IsNearlyEqual(NStr, 1.f, 1e-6f), TEXT("NormalStrength did not round-trip"));
	AddErrorIfFalse(MID->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("RoughnessMix")), RMix)
		&& FMath::IsNearlyEqual(RMix, 1.f, 1e-6f), TEXT("RoughnessMix did not round-trip"));
	AddInfo(TEXT("M_FS_Textured: BaseTexture/Tint/TileSize/Roughness + Normal/Roughness maps contract OK"));
	return true;
}

// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSAreaTexturedMaterialTest, "FS.Area.TexturedMaterials", FSTest::Flags)
bool FFSAreaTexturedMaterialTest::RunTest(const FString& Parameters)
{
	// S8 step 3 (owner 2026-12-13): an area material may name a tiling PNG; the builder then instances
	// M_FS_Textured with BaseTexture + a mean-preserving Tint, and falls back to flat colour when the texture
	// is missing. Pins parse, name validation, the tint maths, the mip chain and the fallback.
	FFSAreaDef Def;
	FString Error;
	const FString Json = TEXT(R"JSON({ "name": "tex",
	  "materials": { "siding": {"color": [0.30,0.20,0.10], "roughness": 0.8, "texture": "T_Wood", "tiling_cm": 150},
	                 "pbr":    {"color": [0.46,0.38,0.29], "roughness": 0.85, "texture": "T_CabinSiding",
	                            "normal_texture": "T_CabinSiding_NM", "roughness_texture": "T_CabinSiding_R", "tiling_cm": 200},
	                 "ghost":  {"color": [0.20,0.40,0.60], "texture": "T_DoesNotExist"},
	                 "plain":  {"color": [0.5,0.5,0.5]} },
	  "objects": [
	    { "name": "Wall", "shape": "cube", "pos": [0,0,100], "size": [400,20,200], "mat": "siding" },
	    { "name": "Pbr", "shape": "cube", "pos": [300,0,50], "size": [100,100,100], "mat": "pbr" },
	    { "name": "Ghost", "shape": "cube", "pos": [600,0,50], "size": [100,100,100], "mat": "ghost" },
	    { "name": "Plain", "shape": "cube", "pos": [900,0,50], "size": [100,100,100], "mat": "plain" }
	  ] })JSON");
	if (!FFSAreaDef::Parse(Json, Def, Error)) { AddError(TEXT("parse failed: ") + Error); return true; }
	AddErrorIfFalse(Def.Materials[TEXT("siding")].Texture == TEXT("T_Wood") && FMath::IsNearlyEqual(Def.Materials[TEXT("siding")].TilingCm, 150.f),
		TEXT("texture / tiling_cm parsed"));
	AddErrorIfFalse(Def.Materials[TEXT("pbr")].NormalTexture == TEXT("T_CabinSiding_NM")
		&& Def.Materials[TEXT("pbr")].RoughnessTexture == TEXT("T_CabinSiding_R"),
		TEXT("normal_texture / roughness_texture parsed"));
	AddErrorIfFalse(Def.Materials[TEXT("siding")].NormalTexture.IsEmpty() && Def.Materials[TEXT("plain")].RoughnessTexture.IsEmpty(),
		TEXT("untextured material keeps flat PBR fallbacks"));
	AddErrorIfFalse(Def.Materials[TEXT("plain")].Texture.IsEmpty() && FMath::IsNearlyEqual(Def.Materials[TEXT("plain")].TilingCm, 200.f),
		TEXT("untextured material keeps defaults"));
	FFSAreaDef Bad;
	AddErrorIfFalse(!FFSAreaDef::Parse(TEXT(R"({"materials":{"m":{"color":[1,1,1],"texture":"../../secret"}}})"), Bad, Error), TEXT("path-like texture name rejected"));
	AddErrorIfFalse(!FFSAreaDef::Parse(TEXT(R"({"materials":{"m":{"color":[1,1,1],"texture":"T_Wood","tiling_cm":0}}})"), Bad, Error), TEXT("tiling_cm 0 rejected"));
	AddErrorIfFalse(!FFSAreaDef::Parse(TEXT(R"({"materials":{"m":{"color":[1,1,1],"normal_texture":"T_CabinSiding_NM"}}})"), Bad, Error),
		TEXT("normal_texture without texture rejected"));
	AddErrorIfFalse(!FFSAreaDef::Parse(TEXT(R"({"materials":{"m":{"color":[1,1,1],"texture":"T_Wood","normal_texture":"../evil"}}})"), Bad, Error),
		TEXT("path-like normal_texture rejected"));

	// Tint maths: mean(texture) * tint == target colour; a black texture is left white.
	const FLinearColor T = AFSAreaBuilder::TextureTint(FLinearColor(0.3f, 0.2f, 0.1f), FLinearColor(0.6f, 0.4f, 0.05f));
	AddErrorIfFalse(FMath::IsNearlyEqual(T.R, 0.5f) && FMath::IsNearlyEqual(T.G, 0.5f) && FMath::IsNearlyEqual(T.B, 2.f), TEXT("tint = target / mean"));
	AddErrorIfFalse(AFSAreaBuilder::TextureTint(FLinearColor(0.3f, 0.2f, 0.1f), FLinearColor::Black).Equals(FLinearColor::White), TEXT("black mean -> white tint"));

	// Loader: 1024^2 PNG -> 11 mips, wrap addressing, sRGB, plausible linear mean.
	FLinearColor Mean;
	UTexture2D* Tex = AFSAreaBuilder::LoadTilingTexture(TEXT("T_Wood"), GetTransientPackage(), Mean);
	AddErrorIfFalse(Tex != nullptr, TEXT("T_Wood loads"));
	if (Tex)
	{
		AddErrorIfFalse(Tex->GetSizeX() == 1024 && Tex->GetSizeY() == 1024 && Tex->GetNumMips() == 11,
			FString::Printf(TEXT("T_Wood %dx%d with %d mips, expected 1024x1024 x 11"), Tex->GetSizeX(), Tex->GetSizeY(), Tex->GetNumMips()));
		AddErrorIfFalse(Tex->SRGB && Tex->AddressX == TA_Wrap && Tex->AddressY == TA_Wrap, TEXT("sRGB + wrap"));
		AddErrorIfFalse(Mean.R > 0.02f && Mean.R < 0.9f && Mean.G > 0.02f && Mean.B > 0.005f, FString::Printf(TEXT("T_Wood mean %s"), *Mean.ToString()));
	}
	FLinearColor Unused;
	AddErrorIfFalse(AFSAreaBuilder::LoadTilingTexture(TEXT("T_DoesNotExist"), GetTransientPackage(), Unused) == nullptr, TEXT("missing PNG -> nullptr"));

	// R67: bLinear load of a real normal map - sRGB OFF, mean in raw bytes (a DX normal averages blue-high).
	FLinearColor NMean;
	UTexture2D* NTex = AFSAreaBuilder::LoadTilingTexture(TEXT("T_CabinSiding_NM"), GetTransientPackage(), NMean, /*bLinear=*/true);
	AddErrorIfFalse(NTex != nullptr, TEXT("T_CabinSiding_NM loads"));
	if (NTex)
	{
		AddErrorIfFalse(!NTex->SRGB && NTex->GetNumMips() == 11, TEXT("normal map: sRGB off, full mip chain"));
		AddErrorIfFalse(NMean.B > 0.85f && NMean.B > NMean.R && NMean.R > 0.2f,
			FString::Printf(TEXT("normal mean %s (blue-high raw bytes)"), *NMean.ToString()));
	}

	// Builder: textured MID on the wall, flat fallback on the ghost, untouched flat material on the plain box.
	FSTest::FScopedTestWorld TW;
	AFSAreaBuilder* B = TW.World->SpawnActor<AFSAreaBuilder>();
	if (!B) { AddError(TEXT("builder spawn failed")); return true; }
	B->Build(Def);
	auto MidOf = [B](const TCHAR* Name) -> UMaterialInstanceDynamic*
	{
		UPrimitiveComponent* C = B->FindObject(Name);
		return C ? Cast<UMaterialInstanceDynamic>(C->GetMaterial(0)) : nullptr;
	};
	const FString TexturedParent = FString(AFSAreaBuilder::TexturedMaterialPath());
	UMaterialInstanceDynamic* Wall = MidOf(TEXT("Wall"));
	AddErrorIfFalse(Wall && Wall->Parent && Wall->Parent->GetPathName() == TexturedParent,
		FString::Printf(TEXT("Wall parent %s, expected %s"), Wall && Wall->Parent ? *Wall->Parent->GetPathName() : TEXT("<none>"), *TexturedParent));
	if (Wall)
	{
		UTexture* Bound = nullptr;
		AddErrorIfFalse(Wall->GetTextureParameterValue(FHashedMaterialParameterInfo(TEXT("BaseTexture")), Bound) && Bound
			&& Bound == B->FindLoadedTexture(TEXT("T_Wood")), TEXT("Wall BaseTexture bound to the loaded PNG"));
		float Tile = 0.f;
		AddErrorIfFalse(Wall->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("TileSize")), Tile) && FMath::IsNearlyEqual(Tile, 150.f),
			TEXT("Wall TileSize = tiling_cm"));
		FLinearColor Tint;
		const bool bTint = Wall->GetVectorParameterValue(FHashedMaterialParameterInfo(TEXT("Tint")), Tint);
		AddErrorIfFalse(bTint && Tex && FMath::IsNearlyEqual(Tint.R * Mean.R, 0.3f, 1e-3f) && FMath::IsNearlyEqual(Tint.G * Mean.G, 0.2f, 1e-3f)
			&& FMath::IsNearlyEqual(Tint.B * Mean.B, 0.1f, 1e-3f), FString::Printf(TEXT("Wall tint %s keeps the mean"), *Tint.ToString()));
	}
	// R67: the pbr material binds both maps and flips the mix scalars; the mapless siding keeps the flat fallback.
	UMaterialInstanceDynamic* Pbr = MidOf(TEXT("Pbr"));
	AddErrorIfFalse(Pbr && Pbr->Parent && Pbr->Parent->GetPathName() == TexturedParent, TEXT("Pbr parent is M_FS_Textured"));
	if (Pbr)
	{
		UTexture* NBound = nullptr;
		AddErrorIfFalse(Pbr->GetTextureParameterValue(FHashedMaterialParameterInfo(TEXT("NormalTexture")), NBound) && NBound
			&& NBound == B->FindLoadedTexture(TEXT("T_CabinSiding_NM")), TEXT("Pbr NormalTexture bound to the loaded PNG"));
		UTexture* RBound = nullptr;
		AddErrorIfFalse(Pbr->GetTextureParameterValue(FHashedMaterialParameterInfo(TEXT("RoughnessTexture")), RBound) && RBound
			&& RBound == B->FindLoadedTexture(TEXT("T_CabinSiding_R")), TEXT("Pbr RoughnessTexture bound to the loaded PNG"));
		float NS = 0.f, RM = 0.f;
		AddErrorIfFalse(Pbr->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("NormalStrength")), NS) && FMath::IsNearlyEqual(NS, 1.f, 1e-6f),
			TEXT("Pbr NormalStrength = 1"));
		AddErrorIfFalse(Pbr->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("RoughnessMix")), RM) && FMath::IsNearlyEqual(RM, 1.f, 1e-6f),
			TEXT("Pbr RoughnessMix = 1"));
	}
	if (Wall)
	{
		// Unset texture params fall back to the engine DefaultTexture placeholder, so the flat-fallback
		// check is "siding resolves to the placeholder, never to a loaded PBR map".
		UTexture* WBound = nullptr;
		Wall->GetTextureParameterValue(FHashedMaterialParameterInfo(TEXT("NormalTexture")), WBound);
		AddErrorIfFalse(WBound != B->FindLoadedTexture(TEXT("T_CabinSiding_NM")),
			TEXT("flat fallback: siding must not resolve NormalTexture to a PBR map"));
	}
	double WallTex = -1, GhostTex = -1;
	AddErrorIfFalse(B->GetObjectNumber(TEXT("Wall"), TEXT("textured"), WallTex) && WallTex == 1.0
		&& B->GetObjectNumber(TEXT("Ghost"), TEXT("textured"), GhostTex) && GhostTex == 0.0,
		FString::Printf(TEXT("object.<Name>.textured: Wall %.0f (want 1), Ghost %.0f (want 0)"), WallTex, GhostTex));
	const FString FlatParent = FString(AFSAreaBuilder::BaseMaterialPath());
	for (const TCHAR* Name : { TEXT("Ghost"), TEXT("Plain") })
	{
		UMaterialInstanceDynamic* M = MidOf(Name);
		AddErrorIfFalse(M && M->Parent && M->Parent->GetPathName() == FlatParent, FString::Printf(TEXT("%s falls back to the flat-colour material"), Name));
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSGamepadBindingsTest, "FS.Input.GamepadBindings", FSTest::Flags)
bool FFSGamepadBindingsTest::RunTest(const FString&)
{
	for (const FSInput::FGamepadBinding& B : FSInput::GetGamepadBindings())
	{
		const FKey K(B.KeyName);
		AddErrorIfFalse(K.IsValid() && K.IsGamepadKey(), FString::Printf(TEXT("%s is a valid gamepad key"), B.KeyName));
	}
	AddErrorIfFalse(FSInput::DescribeGamepadKey(TEXT("Gamepad_FaceButton_Bottom")) == TEXT("Jump"), TEXT("A = Jump"));
	AddErrorIfFalse(FSInput::DescribeGamepadKey(TEXT("Gamepad_LeftX")) == TEXT("Move"), TEXT("LeftX folds into Move"));
	AddErrorIfFalse(FSInput::DescribeGamepadKey(TEXT("Gamepad_RightY")) == TEXT("Look"), TEXT("RightY folds into Look"));
	AddErrorIfFalse(FSInput::DescribeGamepadKey(TEXT("SpaceBar")).IsEmpty(), TEXT("keyboard key has no gamepad action"));
	AddErrorIfFalse(FSInput::GetControlsHint().Contains(TEXT("LT ki charge")), TEXT("hint mentions ki charge"));
	return true;
}

// ---------------------------------------------------------------------------
// S6 (owner 2026-12-13): gas_target training props register LightAttack damage through GAS.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSPropTargetTest, "FS.GAS.PropTargets", FSTest::Flags)
bool FFSPropTargetTest::RunTest(const FString&)
{
	// The area JSON field parses onto FFSAreaObject (gen_area.py whitelist drops it, so JSONs are hand-patched).
	FFSAreaDef Def;
	FString Err;
	const bool bParsed = FFSAreaDef::Parse(TEXT("{\"objects\":[{\"name\":\"P\",\"shape\":\"cube\",\"pos\":[0,0,0],\"size\":[1,1,1],\"gas_target\":250}]}"), Def, Err);
	AddErrorIfFalse(bParsed && Def.Objects.Num() == 1 && FMath::IsNearlyEqual(Def.Objects[0].GasTarget, 250.f),
		FString::Printf(TEXT("gas_target parses from area JSON (%s)"), *Err));

	FSTest::FScopedTestWorld TW;
	AFSCharacter* Attacker = FSTest::SpawnFighter(TW.World, FVector(0, 0, 200));
	FActorSpawnParameters P;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AFSPropTarget* Prop = TW.World->SpawnActor<AFSPropTarget>(AFSPropTarget::StaticClass(), FVector(300, 0, 200), FRotator::ZeroRotator, P);
	if (!Attacker || !Prop) { AddError(TEXT("spawn failed")); return true; }
	Prop->Setup(400.f, FVector(40.f, 40.f, 110.f));

	UAbilitySystemComponent* Src = Attacker->GetAbilitySystemComponent();
	UAbilitySystemComponent* Dst = Prop->GetAbilitySystemComponent();
	FGameplayEffectSpecHandle Spec = Src->MakeOutgoingSpec(UFSGE_Damage::StaticClass(), 1.f, Src->MakeEffectContext());
	Spec.Data->SetSetByCallerMagnitude(FFSTags::DataDamage(), -FSTuning::LightDamage);
	Src->ApplyGameplayEffectSpecToTarget(*Spec.Data.Get(), Dst);
	Prop->OnHitTaken(FVector::ForwardVector);

	double V = 0.0;
	AddErrorIfFalse(Prop->GetDebugNumber(TEXT("attr.Health"), V) && FMath::IsNearlyEqual(V, 400.0 - FSTuning::LightDamage),
		FString::Printf(TEXT("prop health %g after a %g-damage swing (want %g)"), V, FSTuning::LightDamage, 400.0 - FSTuning::LightDamage));
	AddErrorIfFalse(Prop->GetDebugNumber(TEXT("hits_taken"), V) && FMath::IsNearlyEqual(V, 1.0), TEXT("prop counts the hit"));
	AddErrorIfFalse(Prop->GetDebugNumber(TEXT("attr.MaxHealth"), V) && FMath::IsNearlyEqual(V, FSTuning::MaxHealth), TEXT("prop max health untouched"));
	return true;
}

// R51 bug: the hit wobble never moved anything. AFSAreaBuilder spawned every area mesh Static and a
// registered Static component refuses SetRelativeLocation in an initialized game world (engine
// CheckStaticMobilityAndWarn -> ~220 "has to be 'Movable'" PIE warnings per suite run, props frozen).
// Pins: gas_target visuals spawn Movable, plain decor stays Static, SetVisualComponent upgrades a
// Static visual, and the wobble REALLY displaces the visual (wobble_peak) and returns it to rest.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSPropWobbleTest, "FS.GAS.PropWobble", FSTest::Flags)
bool FFSPropWobbleTest::RunTest(const FString&)
{
	FFSAreaDef Def;
	FString Err;
	const bool bParsed = FFSAreaDef::Parse(TEXT(R"JSON({ "name": "wobble",
	  "objects": [
	    { "name": "Bag",   "shape": "cylinder", "pos": [0,0,100],   "size": [40,40,110], "gas_target": 400 },
	    { "name": "Decor", "shape": "cube",     "pos": [400,0,50],  "size": [50,50,100] }
	  ] })JSON"), Def, Err);
	if (!bParsed) { AddError(Err); return true; }

	FSTest::FScopedTestWorld TW;
	AFSAreaBuilder* B = TW.World->SpawnActor<AFSAreaBuilder>();
	if (!B) { AddError(TEXT("builder spawn failed")); return true; }
	B->Build(Def);
	UStaticMeshComponent* BagComp = FindObject<UStaticMeshComponent>(B, TEXT("Bag"));
	UStaticMeshComponent* DecorComp = FindObject<UStaticMeshComponent>(B, TEXT("Decor"));
	AFSPropTarget* Prop = Cast<AFSPropTarget>(B->FindNamedActor(TEXT("Bag")));
	if (!BagComp || !DecorComp || !Prop) { AddError(TEXT("built Bag/Decor components or Bag prop missing")); return true; }
	AddErrorIfFalse(BagComp->Mobility == EComponentMobility::Movable, TEXT("gas_target visual spawns Movable"));
	AddErrorIfFalse(DecorComp->Mobility == EComponentMobility::Static, TEXT("plain decor stays Static"));

	auto RunWobble = [](AFSPropTarget* P)
	{
		P->OnHitTaken(FVector(0, 1, 0));
		for (int32 i = 0; i < 12; ++i) { P->TickHitReaction(1.f / 60.f); }
	};
	const FVector Rest = BagComp->GetRelativeLocation();
	RunWobble(Prop);
	double Peak = 0.0;
	AddErrorIfFalse(Prop->GetDebugNumber(TEXT("wobble_peak"), Peak) && Peak >= 2.0,
		FString::Printf(TEXT("built prop visual moved %.2f cm on a hit (want >= 2)"), Peak));
	for (int32 i = 0; i < 60; ++i) { Prop->TickHitReaction(1.f / 60.f); }
	AddErrorIfFalse(BagComp->GetRelativeLocation().Equals(Rest, 0.01),
		FString::Printf(TEXT("visual back at rest after the wobble (%s vs %s)"), *BagComp->GetRelativeLocation().ToString(), *Rest.ToString()));

	// A Static visual linked by hand gets upgraded too (defence in depth for any other caller).
	FActorSpawnParameters P;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AFSPropTarget* Prop2 = TW.World->SpawnActor<AFSPropTarget>(AFSPropTarget::StaticClass(), FVector(800, 0, 100), FRotator::ZeroRotator, P);
	if (!Prop2) { AddError(TEXT("prop spawn failed")); return true; }
	Prop2->Setup(300.f, FVector(30.f, 30.f, 150.f));
	UStaticMeshComponent* Vis = NewObject<UStaticMeshComponent>(Prop2, TEXT("Post"));
	Vis->SetMobility(EComponentMobility::Static);
	Vis->SetupAttachment(Prop2->GetRootComponent());
	Vis->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
	Vis->RegisterComponent();
	Prop2->SetVisualComponent(Vis);
	AddErrorIfFalse(Vis->Mobility == EComponentMobility::Movable, TEXT("SetVisualComponent makes a Static visual Movable"));
	RunWobble(Prop2);
	AddErrorIfFalse(Prop2->GetDebugNumber(TEXT("wobble_peak"), Peak) && Peak >= 2.0,
		FString::Printf(TEXT("hand-linked visual moved %.2f cm on a hit (want >= 2)"), Peak));
	return true;
}

// ---------------------------------------------------------------------------
// Visuals overhaul (owner 2026-12-13): data-driven instanced scatter (grass, crop rows). Placement is
// pure and deterministic; exclusion zones only ever REMOVE candidates (survivors are bit-identical).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSScatterPlacementTest, "FS.Area.ScatterPlacement", FSTest::Flags)
bool FFSScatterPlacementTest::RunTest(const FString&)
{
	auto ParseOne = [this](const FString& ScatterJson, FFSScatter& Out, FString& Err) -> bool
	{
		FFSAreaDef D;
		const bool bOk = FFSAreaDef::Parse(TEXT("{\"scatter\":[") + ScatterJson + TEXT("]}"), D, Err);
		if (bOk && D.Scatter.Num() == 1) { Out = D.Scatter[0]; }
		return bOk && D.Scatter.Num() == 1;
	};
	FFSScatter Rect, RectEx, Ell, Rows;
	FString Err;
	const FString RectJson = TEXT("{\"name\":\"lawn\",\"meshes\":[\"/Game/A\",\"/Game/B\"],\"weights\":[3,1],\"region\":{\"type\":\"rect\",\"center\":[100,-50],\"size\":[1000,600],\"yaw\":20},\"density\":40,\"height\":[5,9],\"seed\":7,\"tint_jitter\":0.1,\"cull_distance\":3000}");
	AddErrorIfFalse(ParseOne(RectJson, Rect, Err), TEXT("rect scatter parses: ") + Err);
	AddErrorIfFalse(ParseOne(RectJson.LeftChop(1) + TEXT(",\"exclude\":[{\"type\":\"ellipse\",\"center\":[100,-50],\"size\":[300,200]},{\"type\":\"polygon\",\"points\":[[-400,-300],[-200,-300],[-300,0]]}]}"), RectEx, Err), TEXT("exclude parses: ") + Err);
	AddErrorIfFalse(ParseOne(TEXT("{\"meshes\":[\"/Game/A\"],\"region\":{\"type\":\"ellipse\",\"center\":[0,0],\"size\":[800,400]},\"density\":25}"), Ell, Err), TEXT("ellipse parses: ") + Err);
	AddErrorIfFalse(ParseOne(TEXT("{\"name\":\"crops\",\"meshes\":[\"/Game/C\"],\"rows\":{\"start\":[0,0],\"end\":[300,0],\"count\":3,\"spacing\":60,\"step\":30,\"jitter\":4}}"), Rows, Err), TEXT("rows parse: ") + Err);
	AddErrorIfFalse(Rect.CullEnd == 3000.f && FMath::IsNearlyEqual(Rect.CullStart, 2400.f) && Rect.Height.Y == 9.0 && Rect.Weights.Num() == 2, TEXT("rect fields (cull 2400..3000, height, weights)"));

	// determinism
	TArray<FFSScatterInstance> A, A2, AEx, E, R;
	FFSScatterPlacer::Place(Rect, A);
	FFSScatterPlacer::Place(Rect, A2);
	bool bSame = A.Num() == A2.Num();
	for (int32 i = 0; bSame && i < A.Num(); ++i) { bSame = A[i].Location == A2[i].Location && A[i].Rotation == A2[i].Rotation && A[i].MeshIndex == A2[i].MeshIndex; }
	AddErrorIfFalse(bSame && A.Num() > 0, TEXT("same entry + seed -> identical instances"));
	// count ~ density x area (rect 60 m2 x 40 = 2400), all inside the rotated rect
	const int32 Want = FFSScatterPlacer::TargetCount(Rect);
	AddErrorIfFalse(Want == 2400, FString::Printf(TEXT("rect target %d (want 2400)"), Want));
	AddErrorIfFalse(FMath::Abs(A.Num() - Want) <= Want / 10, FString::Printf(TEXT("rect placed %d ~ %d"), A.Num(), Want));
	int32 Outside = 0, MeshA = 0;
	for (const FFSScatterInstance& I : A) { Outside += Rect.Region.Contains(FVector2D(I.Location)) ? 0 : 1; MeshA += I.MeshIndex == 0 ? 1 : 0; }
	AddErrorIfFalse(Outside == 0, FString::Printf(TEXT("%d instances outside the rect"), Outside));
	AddErrorIfFalse(MeshA > A.Num() * 0.65 && MeshA < A.Num() * 0.85, FString::Printf(TEXT("weights 3:1 -> mesh 0 share %.2f"), (double)MeshA / FMath::Max(1, A.Num())));
	FFSScatter Seed2 = Rect; Seed2.Seed = 8;
	TArray<FFSScatterInstance> S2;
	FFSScatterPlacer::Place(Seed2, S2);
	AddErrorIfFalse(S2.Num() > 0 && (S2[0].Location != A[0].Location), TEXT("another seed -> another layout"));
	// exclusion = exact subset
	FFSScatterPlacer::Place(RectEx, AEx);
	int32 j = 0, Matched = 0;
	bool bSubset = true;
	for (const FFSScatterInstance& I : AEx)
	{
		while (j < A.Num() && A[j].Location != I.Location) { ++j; }
		if (j >= A.Num() || A[j].Rotation != I.Rotation || A[j].ScaleT != I.ScaleT) { bSubset = false; break; }
		++Matched; ++j;
	}
	int32 Removed = 0;
	for (const FFSScatterInstance& I : A) { for (const FFSScatterRegion& X : RectEx.Exclude) { if (X.Contains(FVector2D(I.Location))) { ++Removed; break; } } }
	AddErrorIfFalse(bSubset && AEx.Num() == A.Num() - Removed && Removed > 0,
		FString::Printf(TEXT("exclusion subset: %d kept of %d, %d excluded"), AEx.Num(), A.Num(), Removed));
	// ellipse: pi*8*4/4 m2 x 25 ~ 628
	FFSScatterPlacer::Place(Ell, E);
	AddErrorIfFalse(FMath::Abs(E.Num() - 628) <= 63, FString::Printf(TEXT("ellipse placed %d ~ 628"), E.Num()));
	// rows: 3 rows x (300/30 + 1) = 33, rows 60 cm apart
	FFSScatterPlacer::Place(Rows, R);
	AddErrorIfFalse(R.Num() == 33 && FFSScatterPlacer::TargetCount(Rows) == 33, FString::Printf(TEXT("rows placed %d (want 33)"), R.Num()));
	if (R.Num() == 33) { AddErrorIfFalse(FMath::Abs(R[22].Location.Y - 120.0) <= 4.01 && FMath::Abs(R[0].Location.X) <= 4.01, TEXT("row 2 at +120 cm, jitter <= 4")); }

	// rejects
	const TCHAR* Bad[] = {
		TEXT("{\"region\":{\"type\":\"rect\",\"center\":[0,0],\"size\":[10,10]},\"density\":1}"),                              // no meshes
		TEXT("{\"meshes\":[\"SM_X\"],\"region\":{\"type\":\"rect\",\"center\":[0,0],\"size\":[10,10]},\"density\":1}"),          // not a path
		TEXT("{\"meshes\":[\"/Game/A\"],\"region\":{\"type\":\"blob\"},\"density\":1}"),                                         // bad region
		TEXT("{\"meshes\":[\"/Game/A\"],\"region\":{\"type\":\"rect\",\"center\":[0,0],\"size\":[10,10]}}"),                     // no density/count
		TEXT("{\"meshes\":[\"/Game/A\"],\"region\":{\"type\":\"polygon\",\"points\":[[0,0],[1,1]]},\"density\":1}"),             // 2-pt polygon
		TEXT("{\"meshes\":[\"/Game/A\"],\"weights\":[1,2],\"region\":{\"type\":\"rect\",\"center\":[0,0],\"size\":[10,10]},\"density\":1}"),
		TEXT("{\"meshes\":[\"/Game/A\"],\"rows\":{\"start\":[0,0],\"end\":[0,0],\"count\":2,\"step\":30}}"),
	};
	for (const TCHAR* B : Bad)
	{
		FFSScatter Tmp;
		FString E2;
		AddErrorIfFalse(!ParseOne(B, Tmp, E2) && !E2.IsEmpty(), FString::Printf(TEXT("rejects %s"), B));
	}
	return true;
}

// ---------------------------------------------------------------------------
// Visuals overhaul: material extras parse (shader / native / slots) and a mesh with native=true keeps
// its imported slot materials while slots{} overrides a named slot.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSAreaNativeMaterialsTest, "FS.Area.NativeMaterials", FSTest::Flags)
bool FFSAreaNativeMaterialsTest::RunTest(const FString&)
{
	FFSAreaDef Def;
	FString Err;
	const bool bOk = FFSAreaDef::Parse(TEXT(R"JSON({ "materials": {
	  "lawn": {"color":[0.2,0.3,0.1], "shader":"ground", "texture":"T_GrassLawn", "texture2":"T_Grass", "tiling2_cm":53, "detail_blend":0.3,
	           "macro_texture":"T_LawnMacro", "macro_cm":1800, "colors":{"sun":[0.3,0.4,0.1],"mid":[0.2,0.3,0.05],"dark":[0.1,0.15,0.03]}},
	  "/Game/X/SM_Y": {"native": true, "slots": {"Roof": "lawn"}} } })JSON"), Def, Err);
	AddErrorIfFalse(bOk, TEXT("extras parse: ") + Err);
	if (bOk)
	{
		const FFSAreaMaterial& L = Def.Materials[TEXT("lawn")];
		AddErrorIfFalse(L.Shader == TEXT("ground") && L.Texture2 == TEXT("T_Grass") && L.Tiling2Cm == 53.f && L.DetailBlend == 0.3f
			&& L.MacroTexture == TEXT("T_LawnMacro") && L.MacroCm == 1800.f && FMath::IsNearlyEqual(L.ColorSun.G, 0.4f), TEXT("ground fields"));
		const FFSAreaMaterial& N = Def.Materials[TEXT("/Game/X/SM_Y")];
		AddErrorIfFalse(N.bNative && N.Slots.FindRef(TEXT("Roof")) == TEXT("lawn"), TEXT("native + slots"));
	}
	FFSAreaDef Tmp;
	AddErrorIfFalse(!FFSAreaDef::Parse(TEXT("{\"materials\":{\"a\":{\"shader\":\"chrome\"}}}"), Tmp, Err), TEXT("unknown shader rejected"));
	AddErrorIfFalse(!FFSAreaDef::Parse(TEXT("{\"materials\":{\"a\":{\"texture2\":\"../x\"}}}"), Tmp, Err), TEXT("path texture2 rejected"));
	AddErrorIfFalse(!FFSAreaDef::Parse(TEXT("{\"materials\":{\"a\":{\"slots\":{\"s\":3}}}}"), Tmp, Err), TEXT("non-string slot rejected"));
	for (const TCHAR* Sh : { TEXT("ground"), TEXT("patch"), TEXT("foliage") }) { AddErrorIfFalse(AFSAreaBuilder::ShaderMaterialPath(Sh) != nullptr, Sh); }

	// Build: native keeps the mesh's own slot materials; slots{} overrides by slot name.
	const FString MeshPath = TEXT("/Game/Meshes/Nature/SM_Bush");
	UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *MeshPath);
	AddErrorIfFalse(Mesh != nullptr && Mesh->GetStaticMaterials().Num() > 0, TEXT("SM_Bush with material slots"));
	if (!Mesh || Mesh->GetStaticMaterials().Num() == 0) { return true; }
	const int32 Last = Mesh->GetStaticMaterials().Num() - 1;
	const FString SlotName = Mesh->GetStaticMaterials()[Last].MaterialSlotName.ToString();
	const FString Json = FString::Printf(TEXT(R"JSON({ "materials": {
	  "red": {"color":[0.8,0.1,0.1]},
	  "/Game/Meshes/Nature/SM_Bush": {"color":[0.2,0.4,0.15], "native": true, "slots": {"%s": "red"}} },
	  "objects": [ { "name": "Nat", "shape": "sphere", "pos": [0,0,50], "size": [100,100,80], "mat": "/Game/Meshes/Nature/SM_Bush", "collide": false } ] })JSON"), *SlotName);
	if (!FFSAreaDef::Parse(Json, Def, Err)) { AddError(Err); return true; }
	FSTest::FScopedTestWorld TW;
	AFSAreaBuilder* B = TW.World->SpawnActor<AFSAreaBuilder>();
	if (!B) { AddError(TEXT("builder spawn failed")); return true; }
	B->Build(Def);
	UPrimitiveComponent* C = B->FindObject(TEXT("Nat"));
	AddErrorIfFalse(C != nullptr, TEXT("Nat spawned"));
	if (!C) { return true; }
	UMaterialInterface* Over = C->GetMaterial(Last);
	const UMaterialInstanceDynamic* OverMID = Cast<UMaterialInstanceDynamic>(Over);
	FLinearColor Got;
	AddErrorIfFalse(OverMID && OverMID->GetVectorParameterValue(FHashedMaterialParameterInfo(AFSAreaBuilder::ColorParamName()), Got) && FMath::IsNearlyEqual(Got.R, 0.8f, 0.01f),
		FString::Printf(TEXT("slot '%s' overridden with 'red'"), *SlotName));
	if (Last > 0)
	{
		AddErrorIfFalse(C->GetMaterial(0) == Mesh->GetMaterial(0), TEXT("native slot 0 keeps the imported material"));
	}
	return true;
}

// ---------------------------------------------------------------------------
// Visuals overhaul: a scatter entry builds HISM instances with height-range scaling, ground contact
// and per-instance custom data; counts are measurable as object.<scatter name>.instances.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFSAreaScatterBuildTest, "FS.Area.MeshRotScale", FSTest::Flags)
bool FFSAreaScatterBuildTest::RunTest(const FString&)
{
	FFSAreaDef Def;
	FString Err;
	const bool bOk = FFSAreaDef::Parse(TEXT(R"JSON({ "materials": { "g": {"color":[0.2,0.3,0.1]} },
	  "objects": [ { "name": "Ground", "shape": "cube", "pos": [0,0,-10], "size": [4000,4000,20], "mat": "g" },
	               { "name": "Box", "shape": "cube", "pos": [0,0,50], "size": [200,200,100], "mat": "g" } ],
	  "scatter": [ { "name": "tufts", "meshes": ["/Game/Meshes/Nature/SM_Bush"], "region": {"type":"rect","center":[0,0],"size":[1000,1000]},
	                 "exclude": [ {"type":"rect","center":[300,300],"size":[200,200]} ],
	                 "density": 20, "height": [20,40], "tilt_max": 5, "align_to_ground": true, "tint_jitter": 0.1, "dry_jitter": 0.3, "cull_distance": 5000, "seed": 3 },
	               { "name": "missing", "meshes": ["/Game/Meshes/Nature/NoSuchMesh"], "region": {"type":"rect","center":[0,0],"size":[100,100]}, "count": 10 } ] })JSON"), Def, Err);
	AddErrorIfFalse(bOk, TEXT("parse: ") + Err);
	if (!bOk) { return true; }
	TArray<FFSScatterInstance> Expect;
	FFSScatterPlacer::Place(Def.Scatter[0], Expect);
	FSTest::FScopedTestWorld TW;
	AFSAreaBuilder* B = TW.World->SpawnActor<AFSAreaBuilder>();
	if (!B) { AddError(TEXT("builder spawn failed")); return true; }
	B->Build(Def);
	double N = -1, M = -1;
	AddErrorIfFalse(B->GetObjectNumber(TEXT("tufts"), TEXT("instances"), N) && N == Expect.Num() && N > 150,
		FString::Printf(TEXT("tufts instances %g (placer %d)"), N, Expect.Num()));
	AddErrorIfFalse(B->GetObjectNumber(TEXT("missing"), TEXT("instances"), M) && M == 0, TEXT("missing mesh -> 0 instances, no crash"));
	AddErrorIfFalse(B->GetTotalScatterInstances() == (int32)N, TEXT("total == sum"));
	TArray<UHierarchicalInstancedStaticMeshComponent*> Comps;
	B->GetComponents(Comps);
	AddErrorIfFalse(Comps.Num() == 1, FString::Printf(TEXT("one HISM per loaded mesh (%d)"), Comps.Num()));
	if (Comps.Num() != 1) { return true; }
	UHierarchicalInstancedStaticMeshComponent* H = Comps[0];
	AddErrorIfFalse(H->GetCollisionEnabled() == ECollisionEnabled::NoCollision && H->NumCustomDataFloats == 2 && H->InstanceEndCullDistance == 5000,
		TEXT("HISM: no collision, 2 custom floats, cull 5000"));
	const FBoxSphereBounds MB = H->GetStaticMesh()->GetBounds();
	int32 BadH = 0, BadZ = 0;
	for (int32 i = 0; i < H->GetInstanceCount(); ++i)
	{
		FTransform T;
		H->GetInstanceTransform(i, T, /*bWorldSpace=*/true);
		const double Height = MB.BoxExtent.Z * 2.0 * T.GetScale3D().Z;
		BadH += (Height < 19.9 || Height > 40.1) ? 1 : 0;
		const double Bottom = T.GetLocation().Z + (MB.Origin.Z - MB.BoxExtent.Z) * T.GetScale3D().Z;
		const FVector2D P(T.GetLocation());
		const bool bOnBox = FMath::Abs(P.X) <= 100.0 && FMath::Abs(P.Y) <= 100.0;
		BadZ += FMath::Abs(Bottom - (bOnBox ? 100.0 : 0.0)) > 1.0 ? 1 : 0;
	}
	AddErrorIfFalse(BadH == 0, FString::Printf(TEXT("%d instances outside the 20..40 cm height range"), BadH));
	AddErrorIfFalse(BadZ == 0, FString::Printf(TEXT("%d instances not standing on the traced ground (box top 100 / ground 0)"), BadZ));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
