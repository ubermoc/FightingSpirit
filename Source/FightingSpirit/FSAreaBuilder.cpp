#include "FSAreaBuilder.h"

#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Components/SkyAtmosphereComponent.h"
#include "GameFramework/PlayerStart.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "ProceduralMeshComponent.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "FSCharacter.h"

DEFINE_LOG_CATEGORY_STATIC(LogFSArea, Log, All);

namespace
{
	constexpr float PlayerHalfHeight = 90.f;   // AFSCharacter capsule half height
	constexpr float SpawnLift = 2.f;           // spawn slightly above the ground

	bool ReadVec(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field, FVector& Out, FString& Err, const FString& Ctx)
	{
		const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
		if (!Obj->TryGetArrayField(Field, Arr)) { return false; }
		if (Arr->Num() != 3) { Err = FString::Printf(TEXT("%s.%s must have 3 numbers"), *Ctx, Field); return false; }
		Out = FVector((*Arr)[0]->AsNumber(), (*Arr)[1]->AsNumber(), (*Arr)[2]->AsNumber());
		return true;
	}

	bool ReadColor(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field, FLinearColor& Out)
	{
		const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
		if (!Obj->TryGetArrayField(Field, Arr) || Arr->Num() < 3) { return false; }
		Out = FLinearColor((*Arr)[0]->AsNumber(), (*Arr)[1]->AsNumber(), (*Arr)[2]->AsNumber(),
			Arr->Num() > 3 ? (*Arr)[3]->AsNumber() : 1.0);
		return true;
	}

	void ReadFloat(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field, float& Out)
	{
		double V;
		if (Obj->TryGetNumberField(Field, V)) { Out = (float)V; }
	}

	FRotator VecToRot(const FVector& V) { return FRotator(V.X, V.Y, V.Z); } // [pitch, yaw, roll]

	bool IsKnownShape(const FString& S)
	{
		return S == TEXT("cube") || S == TEXT("cylinder") || S == TEXT("sphere") || S == TEXT("cone")
			|| S == TEXT("plane") || S == TEXT("prism");
	}
}

// ---------------------------------------------------------------------------
// Parsing (contract 3a)
// ---------------------------------------------------------------------------

FString FFSAreaDef::AreaFilePath(const FString& Area)
{
	return FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Data"), TEXT("Areas"), Area + TEXT(".json"));
}

bool FFSAreaDef::LoadFromFile(const FString& Area, FFSAreaDef& Out, FString& OutError)
{
	const FString Path = AreaFilePath(Area);
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *Path))
	{
		OutError = FString::Printf(TEXT("area file not found: %s"), *Path);
		return false;
	}
	return Parse(Text, Out, OutError);
}

bool FFSAreaDef::Parse(const FString& Json, FFSAreaDef& Out, FString& OutError)
{
	Out = FFSAreaDef();
	TSharedPtr<FJsonObject> Root;
	TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Json);
	if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
	{
		OutError = FString::Printf(TEXT("invalid JSON: %s"), *Reader->GetErrorMessage());
		return false;
	}
	Root->TryGetStringField(TEXT("name"), Out.Name);

	const TSharedPtr<FJsonObject>* Env = nullptr;
	if (Root->TryGetObjectField(TEXT("env"), Env))
	{
		const TSharedPtr<FJsonObject>& E = *Env;
		ReadFloat(E, TEXT("sun_pitch"), Out.Env.SunPitch);
		ReadFloat(E, TEXT("sun_yaw"), Out.Env.SunYaw);
		ReadFloat(E, TEXT("sun_intensity"), Out.Env.SunIntensity);
		ReadColor(E, TEXT("sun_color"), Out.Env.SunColor);
		ReadFloat(E, TEXT("sky_intensity"), Out.Env.SkyIntensity);
		ReadFloat(E, TEXT("fog_density"), Out.Env.FogDensity);
		ReadFloat(E, TEXT("fog_height_falloff"), Out.Env.FogHeightFalloff);
		ReadColor(E, TEXT("fog_color"), Out.Env.FogColor);
		ReadFloat(E, TEXT("exposure_ev"), Out.Env.ExposureEV);
	}

	const TSharedPtr<FJsonObject>* Mats = nullptr;
	if (Root->TryGetObjectField(TEXT("materials"), Mats))
	{
		for (const TPair<FString, TSharedPtr<FJsonValue>>& Pair : (*Mats)->Values)
		{
			const TSharedPtr<FJsonObject>* M = nullptr;
			if (!Pair.Value->TryGetObject(M))
			{
				OutError = FString::Printf(TEXT("materials.%s must be an object"), *Pair.Key);
				return false;
			}
			FFSAreaMaterial Mat;
			ReadColor(*M, TEXT("color"), Mat.Color);
			ReadFloat(*M, TEXT("roughness"), Mat.Roughness);
			(*M)->TryGetBoolField(TEXT("cast_shadow"), Mat.CastShadow);
			Out.Materials.Add(Pair.Key, Mat);
		}
	}

	const TSharedPtr<FJsonObject>* PS = nullptr;
	if (Root->TryGetObjectField(TEXT("player_start"), PS))
	{
		ReadVec(*PS, TEXT("pos"), Out.PlayerStartPos, OutError, TEXT("player_start"));
		ReadFloat(*PS, TEXT("yaw"), Out.PlayerStartYaw);
		Out.bHasPlayerStart = true;
		if (!OutError.IsEmpty()) { return false; }
	}

	const TSharedPtr<FJsonObject>* Cams = nullptr;
	if (Root->TryGetObjectField(TEXT("cameras"), Cams))
	{
		for (const TPair<FString, TSharedPtr<FJsonValue>>& Pair : (*Cams)->Values)
		{
			const TSharedPtr<FJsonObject>* C = nullptr;
			if (!Pair.Value->TryGetObject(C))
			{
				OutError = FString::Printf(TEXT("cameras.%s must be an object"), *Pair.Key);
				return false;
			}
			FFSAreaCamera Cam;
			FVector Rot = FVector::ZeroVector;
			ReadVec(*C, TEXT("pos"), Cam.Pos, OutError, TEXT("cameras.") + Pair.Key);
			if (ReadVec(*C, TEXT("rot"), Rot, OutError, TEXT("cameras.") + Pair.Key)) { Cam.Rot = VecToRot(Rot); }
			ReadFloat(*C, TEXT("fov"), Cam.Fov);
			if (!OutError.IsEmpty()) { return false; }
			Out.Cameras.Add(Pair.Key, Cam);
		}
	}

	const TArray<TSharedPtr<FJsonValue>>* Objects = nullptr;
	if (Root->TryGetArrayField(TEXT("objects"), Objects))
	{
		for (int32 i = 0; i < Objects->Num(); ++i)
		{
			const TSharedPtr<FJsonObject>* O = nullptr;
			const FString Ctx = FString::Printf(TEXT("objects[%d]"), i);
			if (!(*Objects)[i]->TryGetObject(O)) { OutError = Ctx + TEXT(" must be an object"); return false; }
			FFSAreaObject Obj;
			(*O)->TryGetStringField(TEXT("name"), Obj.Name);
			if (!(*O)->TryGetStringField(TEXT("shape"), Obj.Shape)) { OutError = Ctx + TEXT(" missing shape"); return false; }
			Obj.Shape = Obj.Shape.ToLower();
			if (!IsKnownShape(Obj.Shape)) { OutError = FString::Printf(TEXT("%s unknown shape '%s'"), *Ctx, *Obj.Shape); return false; }
			FVector Rot = FVector::ZeroVector;
			ReadVec(*O, TEXT("pos"), Obj.Pos, OutError, Ctx);
			if (ReadVec(*O, TEXT("rot"), Rot, OutError, Ctx)) { Obj.Rot = VecToRot(Rot); }
			if (!(*O)->HasField(TEXT("size"))) { OutError = Ctx + TEXT(" missing size"); return false; }
			ReadVec(*O, TEXT("size"), Obj.Size, OutError, Ctx);
			if (!OutError.IsEmpty()) { return false; }
			(*O)->TryGetStringField(TEXT("mat"), Obj.Mat);
			(*O)->TryGetBoolField(TEXT("collide"), Obj.bCollide);
			Out.Objects.Add(Obj);
		}
	}

	const TArray<TSharedPtr<FJsonValue>>* Spawns = nullptr;
	if (Root->TryGetArrayField(TEXT("spawns"), Spawns))
	{
		for (int32 i = 0; i < Spawns->Num(); ++i)
		{
			const TSharedPtr<FJsonObject>* S = nullptr;
			const FString Ctx = FString::Printf(TEXT("spawns[%d]"), i);
			if (!(*Spawns)[i]->TryGetObject(S)) { OutError = Ctx + TEXT(" must be an object"); return false; }
			FFSAreaSpawn Spawn;
			(*S)->TryGetStringField(TEXT("class"), Spawn.Class);
			(*S)->TryGetStringField(TEXT("name"), Spawn.Name);
			ReadVec(*S, TEXT("pos"), Spawn.Pos, OutError, Ctx);
			ReadFloat(*S, TEXT("yaw"), Spawn.Yaw);
			if (!OutError.IsEmpty()) { return false; }
			Out.Spawns.Add(Spawn);
		}
	}
	return true;
}

FFSAreaDef FFSAreaDef::MakeTestGround()
{
	FFSAreaDef Def;
	Def.Name = TEXT("test_ground");
	FFSAreaMaterial Grass;
	Grass.Color = FLinearColor(0.25f, 0.42f, 0.15f);
	Grass.Roughness = 0.9f;
	Def.Materials.Add(TEXT("grass"), Grass);
	FFSAreaMaterial Stone;
	Stone.Color = FLinearColor(0.45f, 0.43f, 0.4f);
	Def.Materials.Add(TEXT("stone"), Stone);

	FFSAreaObject Ground;
	Ground.Name = TEXT("Ground");
	Ground.Shape = TEXT("cube");
	Ground.Pos = FVector(0.f, 0.f, -10.f);
	Ground.Size = FVector(10000.f, 10000.f, 20.f);
	Ground.Mat = TEXT("grass");
	Def.Objects.Add(Ground);

	// A few 2 m reference blocks so motion and scale are visible in renders.
	for (int32 i = 0; i < 4; ++i)
	{
		FFSAreaObject Block;
		Block.Shape = TEXT("cube");
		Block.Pos = FVector(600.f + 400.f * i, (i % 2 ? 300.f : -300.f), 100.f);
		Block.Size = FVector(100.f, 100.f, 200.f);
		Block.Mat = TEXT("stone");
		Def.Objects.Add(Block);
	}
	FFSAreaCamera Cam;
	Cam.Pos = FVector(-800.f, 0.f, 600.f);
	Cam.Rot = FRotator(-30.f, 0.f, 0.f);
	Def.Cameras.Add(TEXT("refcam"), Cam);
	return Def;
}

// ---------------------------------------------------------------------------
// Builder
// ---------------------------------------------------------------------------

AFSAreaBuilder::AFSAreaBuilder()
{
	PrimaryActorTick.bCanEverTick = false;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Root->SetMobility(EComponentMobility::Static);
	RootComponent = Root;
}

const TCHAR* AFSAreaBuilder::ShapeMeshPath(const FString& Shape)
{
	if (Shape == TEXT("cube")) { return TEXT("/Engine/BasicShapes/Cube.Cube"); }
	if (Shape == TEXT("cylinder")) { return TEXT("/Engine/BasicShapes/Cylinder.Cylinder"); }
	if (Shape == TEXT("sphere")) { return TEXT("/Engine/BasicShapes/Sphere.Sphere"); }
	if (Shape == TEXT("cone")) { return TEXT("/Engine/BasicShapes/Cone.Cone"); }
	if (Shape == TEXT("plane")) { return TEXT("/Engine/BasicShapes/Plane.Plane"); }
	return nullptr;
}

const TCHAR* AFSAreaBuilder::BaseMaterialPath() { return TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"); }
const TCHAR* AFSAreaBuilder::FallbackMaterialPath() { return TEXT("/Engine/EngineMaterials/DefaultMaterial.DefaultMaterial"); }
FName AFSAreaBuilder::ColorParamName() { return FName(TEXT("Color")); }

UMaterialInterface* AFSAreaBuilder::GetMaterial(const FString& MatName)
{
	if (TObjectPtr<UMaterialInterface>* Cached = MaterialCache.Find(MatName)) { return *Cached; }

	UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, BaseMaterialPath());
	if (!Base)
	{
		UE_LOG(LogFSArea, Error, TEXT("Base material %s missing, using fallback"), BaseMaterialPath());
		Base = LoadObject<UMaterialInterface>(nullptr, FallbackMaterialPath());
	}
	FFSAreaMaterial Def_;
	if (const FFSAreaMaterial* Found = Def.Materials.Find(MatName)) { Def_ = *Found; }
	else if (!MatName.IsEmpty()) { UE_LOG(LogFSArea, Warning, TEXT("Unknown material '%s', using grey"), *MatName); }

	UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Base, this, FName(*(TEXT("MID_") + MatName)));
	MID->SetVectorParameterValue(ColorParamName(), Def_.Color);
	MID->SetScalarParameterValue(TEXT("Roughness"), Def_.Roughness); // no-op if the parent lacks the parameter
	MaterialCache.Add(MatName, MID);
	return MID;
}

void AFSAreaBuilder::SetupCollision(UPrimitiveComponent* Comp, bool bCollide) const
{
	if (bCollide)
	{
		Comp->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
		Comp->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		Comp->SetCollisionResponseToAllChannels(ECR_Block);
	}
	else
	{
		Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
}

void AFSAreaBuilder::Build(const FFSAreaDef& InDef)
{
	Def = InDef;
	UWorld* World = GetWorld();
	check(World);
	UE_LOG(LogFSArea, Display, TEXT("Building area '%s': %d objects, %d spawns"), *Def.Name, Def.Objects.Num(), Def.Spawns.Num());

	SpawnEnvironment(Def.Env);

	// Geometry. Unnamed objects of the same shape+mat+collide share one instanced component.
	TMap<FString, UInstancedStaticMeshComponent*> Instanced;
	for (const FFSAreaObject& Obj : Def.Objects)
	{
		if (Obj.Shape == TEXT("prism") || !Obj.Name.IsEmpty())
		{
			UPrimitiveComponent* Comp = (Obj.Shape == TEXT("prism")) ? SpawnPrism(Obj) : SpawnObject(Obj);
			if (Comp && !Obj.Name.IsEmpty())
			{
				if (NamedObjects.Contains(Obj.Name)) { UE_LOG(LogFSArea, Warning, TEXT("Duplicate object name '%s'"), *Obj.Name); }
				NamedObjects.Add(Obj.Name, Comp);
			}
			continue;
		}
		UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, ShapeMeshPath(Obj.Shape));
		if (!Mesh) { UE_LOG(LogFSArea, Error, TEXT("Missing mesh for shape %s"), *Obj.Shape); continue; }
		const FString Key = FString::Printf(TEXT("%s|%s|%d"), *Obj.Shape, *Obj.Mat, Obj.bCollide ? 1 : 0);
		UInstancedStaticMeshComponent*& ISM = Instanced.FindOrAdd(Key);
		if (!ISM)
		{
			ISM = NewObject<UInstancedStaticMeshComponent>(this);
			ISM->SetMobility(EComponentMobility::Static);
			ISM->SetupAttachment(Root);
			ISM->SetStaticMesh(Mesh);
			ISM->SetMaterial(0, GetMaterial(Obj.Mat));
			if (const FFSAreaMaterial* MD = Def.Materials.Find(Obj.Mat)) { ISM->SetCastShadow(MD->CastShadow); }
			SetupCollision(ISM, Obj.bCollide);
			ISM->RegisterComponent();
			AddInstanceComponent(ISM);
		}
		const FBoxSphereBounds B = Mesh->GetBounds();
		const FVector Base = B.BoxExtent * 2.0;
		const FVector Scale(Base.X > 1.0 ? Obj.Size.X / Base.X : 1.0, Base.Y > 1.0 ? Obj.Size.Y / Base.Y : 1.0, Base.Z > 1.0 ? Obj.Size.Z / Base.Z : 1.0);
		const FVector Loc = Obj.Pos - Obj.Rot.RotateVector(B.Origin * Scale);
		ISM->AddInstance(FTransform(Obj.Rot, Loc, Scale), /*bWorldSpace=*/true);
		++ObjectCount;
	}

	// Player start (pos = feet on the ground), only when the area defines one.
	if (Def.bHasPlayerStart)
	{
		FActorSpawnParameters P;
		P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		const FTransform StartT = Def.GetPlayerSpawnTransform(PlayerHalfHeight + SpawnLift);
		if (APlayerStart* Start = World->SpawnActor<APlayerStart>(APlayerStart::StaticClass(), StartT.GetLocation(), StartT.Rotator(), P))
		{
			PlayerStartActor = Start;
			SpawnedActors.Add(Start);
		}
	}

	// Training dummies: unpossessed fighters.
	for (const FFSAreaSpawn& S : Def.Spawns)
	{
		if (!S.Class.Equals(TEXT("dummy"), ESearchCase::IgnoreCase))
		{
			UE_LOG(LogFSArea, Warning, TEXT("Unknown spawn class '%s'"), *S.Class);
			continue;
		}
		FActorSpawnParameters DP;
		DP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
		const FVector Loc = S.Pos + FVector(0.f, 0.f, PlayerHalfHeight + SpawnLift);
		AFSCharacter* Dummy = World->SpawnActor<AFSCharacter>(AFSCharacter::StaticClass(), Loc, FRotator(0.f, S.Yaw, 0.f), DP);
		if (!Dummy) { continue; }
		Dummy->AutoPossessAI = EAutoPossessAI::Disabled;
		if (!S.Name.IsEmpty())
		{
			Dummy->Tags.Add(FName(*S.Name));
			NamedActors.Add(S.Name, Dummy);
		}
		SpawnedActors.Add(Dummy);
	}
}

UPrimitiveComponent* AFSAreaBuilder::SpawnObject(const FFSAreaObject& Obj)
{
	UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, ShapeMeshPath(Obj.Shape));
	if (!Mesh) { UE_LOG(LogFSArea, Error, TEXT("Missing mesh for shape %s"), *Obj.Shape); return nullptr; }
	UStaticMeshComponent* Comp = NewObject<UStaticMeshComponent>(this, Obj.Name.IsEmpty() ? NAME_None : FName(*Obj.Name));
	Comp->SetMobility(EComponentMobility::Static);
	Comp->SetupAttachment(Root);
	Comp->SetStaticMesh(Mesh);
	const FBoxSphereBounds B = Mesh->GetBounds();
	const FVector Base = B.BoxExtent * 2.0;
	const FVector Scale(Base.X > 1.0 ? Obj.Size.X / Base.X : 1.0, Base.Y > 1.0 ? Obj.Size.Y / Base.Y : 1.0, Base.Z > 1.0 ? Obj.Size.Z / Base.Z : 1.0);
	Comp->SetWorldTransform(FTransform(Obj.Rot, Obj.Pos - Obj.Rot.RotateVector(B.Origin * Scale), Scale));
	Comp->SetMaterial(0, GetMaterial(Obj.Mat));
	if (const FFSAreaMaterial* MD = Def.Materials.Find(Obj.Mat)) { Comp->SetCastShadow(MD->CastShadow); }
	SetupCollision(Comp, Obj.bCollide);
	Comp->RegisterComponent();
	AddInstanceComponent(Comp);
	++ObjectCount;
	return Comp;
}

UPrimitiveComponent* AFSAreaBuilder::SpawnPrism(const FFSAreaObject& Obj)
{
	// Triangle in the X-Z plane (apex up), extruded along Y; local origin = bounding box centre.
	const FVector H = Obj.Size * 0.5;
	const FVector A0(-H.X, -H.Y, -H.Z), B0(H.X, -H.Y, -H.Z), C0(0.f, -H.Y, H.Z);
	const FVector A1(-H.X, H.Y, -H.Z), B1(H.X, H.Y, -H.Z), C1(0.f, H.Y, H.Z);

	TArray<FVector> V;
	TArray<int32> T;
	TArray<FVector> N;
	TArray<FVector2D> UV;
	auto Face = [&](std::initializer_list<FVector> Pts)
	{
		const TArray<FVector> P(Pts);
		const int32 Start = V.Num();
		for (int32 i = 0; i < P.Num(); ++i)
		{
			V.Add(P[i]);
			N.Add(FVector::ZeroVector);
			UV.Add(FVector2D(i == 1 || i == 2 ? 1.0 : 0.0, i >= 2 ? 1.0 : 0.0));
		}
		for (int32 i = 1; i + 1 < P.Num(); ++i)
		{
			T.Add(Start); T.Add(Start + i); T.Add(Start + i + 1);
		}
	};
	Face({ A0, C0, B0 });           // front (-Y)
	Face({ A1, B1, C1 });           // back (+Y)
	Face({ A0, B0, B1, A1 });       // bottom
	Face({ A0, A1, C1, C0 });       // left slope
	Face({ B0, C0, C1, B1 });       // right slope

	// Front-face normal in UE (same formula as KismetProceduralMeshLibrary) is Cross(P2-P0, P1-P0);
	// flip each triangle's winding so that normal points away from the box centre (prism is convex).
	for (int32 i = 0; i + 2 < T.Num(); i += 3)
	{
		const FVector& P0 = V[T[i]]; const FVector& P1 = V[T[i + 1]]; const FVector& P2 = V[T[i + 2]];
		const FVector Centroid = (P0 + P1 + P2) / 3.0;
		const FVector Wound = FVector::CrossProduct(P2 - P0, P1 - P0);
		if (FVector::DotProduct(Wound, Centroid) < 0.0) { Swap(T[i + 1], T[i + 2]); }
	}
	// Flat per-face normals (vertices are not shared between faces).
	for (int32 i = 0; i + 2 < T.Num(); i += 3)
	{
		const FVector Normal = FVector::CrossProduct(V[T[i + 2]] - V[T[i]], V[T[i + 1]] - V[T[i]]).GetSafeNormal();
		N[T[i]] = Normal; N[T[i + 1]] = Normal; N[T[i + 2]] = Normal;
	}

	UProceduralMeshComponent* Comp = NewObject<UProceduralMeshComponent>(this, Obj.Name.IsEmpty() ? NAME_None : FName(*Obj.Name));
	Comp->SetupAttachment(Root);
	Comp->bUseComplexAsSimpleCollision = true;
	Comp->CreateMeshSection_LinearColor(0, V, T, N, UV, TArray<FLinearColor>(), TArray<FProcMeshTangent>(), Obj.bCollide);
	Comp->SetWorldTransform(FTransform(Obj.Rot, Obj.Pos, FVector::OneVector));
	Comp->SetMaterial(0, GetMaterial(Obj.Mat));
	if (const FFSAreaMaterial* MD = Def.Materials.Find(Obj.Mat)) { Comp->SetCastShadow(MD->CastShadow); }
	SetupCollision(Comp, Obj.bCollide);
	Comp->RegisterComponent();
	AddInstanceComponent(Comp);
	++ObjectCount;
	return Comp;
}

void AFSAreaBuilder::SpawnEnvironment(const FFSAreaEnv& Env)
{
	UWorld* World = GetWorld();
	FActorSpawnParameters P;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

	if (ADirectionalLight* Sun = World->SpawnActor<ADirectionalLight>(ADirectionalLight::StaticClass(), FVector(0, 0, 1000), FRotator(Env.SunPitch, Env.SunYaw, 0.f), P))
	{
		if (UDirectionalLightComponent* L = Cast<UDirectionalLightComponent>(Sun->GetLightComponent()))
		{
			L->SetMobility(EComponentMobility::Movable);
			L->SetIntensity(Env.SunIntensity);
			L->SetLightColor(Env.SunColor);
			L->SetAtmosphereSunLight(true);
			L->SetCastShadows(true);
		}
		Sun->SetActorRotation(FRotator(Env.SunPitch, Env.SunYaw, 0.f));
		SpawnedActors.Add(Sun);
	}

	if (AActor* Sky = World->SpawnActor<AActor>(AActor::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, P))
	{
		USkyAtmosphereComponent* Atmo = NewObject<USkyAtmosphereComponent>(Sky, TEXT("SkyAtmosphere"));
		Sky->SetRootComponent(Atmo);
		Atmo->RegisterComponent();
		Sky->AddInstanceComponent(Atmo);
		SpawnedActors.Add(Sky);
	}

	if (ASkyLight* SkyLight = World->SpawnActor<ASkyLight>(ASkyLight::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, P))
	{
		if (USkyLightComponent* S = SkyLight->GetLightComponent())
		{
			S->SetMobility(EComponentMobility::Movable);
			S->SetRealTimeCapture(true);
			S->SetIntensity(Env.SkyIntensity);
			S->RecaptureSky();
		}
		SpawnedActors.Add(SkyLight);
	}

	if (AExponentialHeightFog* Fog = World->SpawnActor<AExponentialHeightFog>(AExponentialHeightFog::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, P))
	{
		if (UExponentialHeightFogComponent* F = Fog->GetComponent())
		{
			F->SetFogDensity(Env.FogDensity);
			F->SetFogHeightFalloff(Env.FogHeightFalloff);
			F->SetFogInscatteringColor(Env.FogColor);
		}
		SpawnedActors.Add(Fog);
	}

	if (APostProcessVolume* PPV = World->SpawnActor<APostProcessVolume>(APostProcessVolume::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, P))
	{
		PPV->bUnbound = true;
		PPV->Priority = 10.f;
		FPostProcessSettings& S = PPV->Settings;
		// Contract 3a: env.exposure_ev = manual EV100, auto exposure off. Manual mode with the
		// physical camera disabled exposes for EV100 = 0; the engine then multiplies by
		// 2^AutoExposureBias, so a bias of -exposure_ev gives exactly EV100 = exposure_ev
		// (PostProcessEyeAdaptation.cpp CalculateManualAutoExposure). The sun is
		// UDirectionalLightComponent::Intensity = env.sun_intensity in lux.
		S.bOverride_AutoExposureMethod = true;
		S.AutoExposureMethod = EAutoExposureMethod::AEM_Manual;
		S.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
		S.AutoExposureApplyPhysicalCameraExposure = false;
		S.bOverride_AutoExposureBias = true;
		S.AutoExposureBias = -Env.ExposureEV;
		SpawnedActors.Add(PPV);
	}
}

bool AFSAreaBuilder::FindCamera(const FString& Name, FFSAreaCamera& Out) const
{
	if (const FFSAreaCamera* C = Def.Cameras.Find(Name)) { Out = *C; return true; }
	return false;
}

UPrimitiveComponent* AFSAreaBuilder::FindObject(const FString& Name) const
{
	const TObjectPtr<UPrimitiveComponent>* Found = NamedObjects.Find(Name);
	return Found ? Found->Get() : nullptr;
}

AActor* AFSAreaBuilder::FindNamedActor(const FString& Name) const
{
	const TObjectPtr<AActor>* Found = NamedActors.Find(Name);
	return Found ? Found->Get() : nullptr;
}

bool AFSAreaBuilder::GetObjectNumber(const FString& Name, const FString& Key, double& Out) const
{
	const UPrimitiveComponent* Comp = FindObject(Name);
	if (!Comp) { return false; }
	const FBox Box = Comp->Bounds.GetBox();
	const FVector Size = Box.GetSize();
	const FVector Center = Box.GetCenter();
	if (Key == TEXT("height")) { Out = Size.Z; return true; }
	if (Key == TEXT("width")) { Out = Size.X; return true; }
	if (Key == TEXT("depth")) { Out = Size.Y; return true; }
	if (Key == TEXT("min_z")) { Out = Box.Min.Z; return true; }
	if (Key == TEXT("max_z")) { Out = Box.Max.Z; return true; }
	if (Key == TEXT("x")) { Out = Center.X; return true; }
	if (Key == TEXT("y")) { Out = Center.Y; return true; }
	if (Key == TEXT("z")) { Out = Center.Z; return true; }
	return false;
}
