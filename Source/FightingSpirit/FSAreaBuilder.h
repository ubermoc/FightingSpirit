#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/PlayerStart.h"
#include "FSAreaBuilder.generated.h"

class UStaticMesh;
class UMaterialInterface;
class UMaterialInstanceDynamic;
class UPrimitiveComponent;
class UTexture2D;
class AFSCharacter;

/** Parsed area file (docs/PLAN.md contract 3a). Units: cm, degrees, Z up, ground at Z = 0. */
struct FIGHTINGSPIRIT_API FFSAreaEnv
{
	float SunPitch = -35.f;
	float SunYaw = 225.f;
	float SunIntensity = 10.f;            // lux (UDirectionalLightComponent::Intensity)
	FLinearColor SunColor = FLinearColor(1.f, 0.95f, 0.88f);
	float SkyIntensity = 1.f;             // USkyLightComponent::Intensity (real-time captured atmosphere)
	float FogDensity = 0.02f;
	float FogHeightFalloff = 0.2f;
	FLinearColor FogColor = FLinearColor(0.75f, 0.8f, 0.85f);
	float ExposureEV = 1.5f;              // manual-exposure EV100 (auto exposure off)
};

struct FIGHTINGSPIRIT_API FFSAreaMaterial
{
	FLinearColor Color = FLinearColor(0.5f, 0.5f, 0.5f);
	float Roughness = 0.8f;
	// R12: casters whose hard shadow stripes a surface the reference keeps clean (e.g. the striking posts
	// banding the sand ring) opt out here; default true keeps every existing area unchanged.
	bool CastShadow = true;
	// S8 step 3 (owner 2026-12-13): optional tiling albedo. Texture names a PNG in Content/Textures
	// (e.g. "T_Wood" -> Content/Textures/T_Wood.png); empty keeps the flat-colour material. With a texture
	// the builder instances M_FS_Textured and Color stays the TARGET MEAN albedo: Tint = Color / mean(texture),
	// so swapping a flat colour for a texture keeps the calibrated average and only adds variation.
	FString Texture;
	float TilingCm = 200.f;               // world cm covered by one texture tile (M_FS_Textured TileSize)
};

struct FIGHTINGSPIRIT_API FFSAreaCamera
{
	FVector Pos = FVector::ZeroVector;
	FRotator Rot = FRotator::ZeroRotator;
	float Fov = 60.f;
};

struct FIGHTINGSPIRIT_API FFSAreaObject
{
	FString Name;             // optional; named objects are measurable
	FString Shape;            // cube|cylinder|sphere|cone|plane|prism (fallback when Mesh fails to load)
	FVector Pos = FVector::ZeroVector;   // centre of the bounding box
	FRotator Rot = FRotator::ZeroRotator;
	FVector Size = FVector(100.f);       // final world size in cm
	FString Mat;
	bool bCollide = true;
	// R30: content mesh override. The frozen gen_area.py whitelist only lets values ride in `mat`, so a
	// mat that looks like an asset path ("/Game/...") is parsed as a StaticMesh path; the materials map
	// still needs an entry under that exact key (it supplies the tint colour). Empty = shape mesh.
	FString Mesh;
	// S6 (owner 2026-12-13): optional gas_target health. >= 0 turns the named object into a GAS
	// training prop: the builder spawns an invisible AFSPropTarget hit proxy that registers LightAttack
	// hits (damage / hits_taken / wobble / health regen). NOTE: the gen_area.py whitelist drops unknown
	// keys, so gas_target is hand-patched into the generated JSON and must be re-added after regen.
	float GasTarget = -1.f;
};

struct FIGHTINGSPIRIT_API FFSAreaSpawn
{
	FString Class;            // "dummy"
	FString Name;
	FVector Pos = FVector::ZeroVector;   // feet position (ground contact)
	float Yaw = 0.f;
	// S9 step 1 (owner 2026-12-13): optional skeletal mesh override (asset path, e.g.
	// "/Game/Characters/TomHollow/SK_TomHollow") so an area can field a different test fighter;
	// empty keeps the class default (Manny). A missing mesh logs a warning and keeps the default.
	FString Mesh;
};

struct FIGHTINGSPIRIT_API FFSAreaDef
{
	FString Name;
	FFSAreaEnv Env;
	TMap<FString, FFSAreaMaterial> Materials;
	FVector PlayerStartPos = FVector::ZeroVector;   // feet position
	float PlayerStartYaw = 0.f;
	bool bHasPlayerStart = false;                 // true when the area file defines player_start
	TMap<FString, FFSAreaCamera> Cameras;
	TArray<FFSAreaObject> Objects;
	TArray<FFSAreaSpawn> Spawns;

	/** Parses contract-3a JSON. Returns false and fills OutError on malformed input. */
	static bool Parse(const FString& Json, FFSAreaDef& Out, FString& OutError);
	/** Loads Content/Data/Areas/<Area>.json. */
	static bool LoadFromFile(const FString& Area, FFSAreaDef& Out, FString& OutError);
	static FString AreaFilePath(const FString& Area);
	/** 100 x 100 m flat test ground used when no area file exists. */
	static FFSAreaDef MakeTestGround();

	/**
	 * Deterministic pawn placement: feet at PlayerStartPos, capsule centre one half-height above,
	 * facing PlayerStartYaw. Shared by the builder's start marker and the scenario subsystem's
	 * snap-on-possession, so both placements always agree.
	 */
	FTransform GetPlayerSpawnTransform(float CapsuleHalfHeight) const
	{
		return FTransform(FRotator(0.f, PlayerStartYaw, 0.f), PlayerStartPos + FVector(0.f, 0.f, CapsuleHalfHeight), FVector::OneVector);
	}
};

/**
 * Builds an area at runtime from FFSAreaDef: BasicShapes geometry scaled from mesh bounds,
 * procedural prisms, dynamic material instances, lighting/sky/fog/fixed exposure, a player
 * start and training dummies. Spawned by AFSGameMode::InitGame before the player spawns.
 */
UCLASS()
class FIGHTINGSPIRIT_API AFSAreaBuilder : public AActor
{
	GENERATED_BODY()

public:
	AFSAreaBuilder();

	/** Engine asset paths the builder loads (also checked by FS.Assets.Load). */
	static const TCHAR* ShapeMeshPath(const FString& Shape);   // nullptr for prism / unknown
	static const TCHAR* BaseMaterialPath();
	static const TCHAR* FallbackMaterialPath();
	static FName ColorParamName();
	/** S8: triplanar textured parent (Content/Data/make_textured_material.py; contract pinned by FS.Assets.TexturedMaterial). */
	static const TCHAR* TexturedMaterialPath();
	/** Content/Textures/<Name>.png; empty when Name is not a plain asset-style identifier ([A-Za-z0-9_]). */
	static FString TextureFilePath(const FString& Name);
	/** Tint that makes mean(texture) * Tint == TargetMean per channel (linear); white when the mean is ~black. */
	static FLinearColor TextureTint(const FLinearColor& TargetMean, const FLinearColor& TextureMeanLinear);
	/**
	 * Loads a tiling albedo PNG as a transient sRGB UTexture2D with a full box-filtered mip chain (wrap
	 * addressing) and returns its mean linear colour. nullptr when the file is missing or unreadable.
	 */
	static UTexture2D* LoadTilingTexture(const FString& Name, UObject* Outer, FLinearColor& OutMeanLinear);

	void Build(const FFSAreaDef& Def);

	const FFSAreaDef& GetDef() const { return Def; }
	/** The single PlayerStart spawned from the area's player_start (nullptr when the def has none). */
	APlayerStart* GetPlayerStartActor() const { return PlayerStartActor; }
	bool FindCamera(const FString& Name, FFSAreaCamera& Out) const;
	UPrimitiveComponent* FindObject(const FString& Name) const;
	AActor* FindNamedActor(const FString& Name) const;
	/** object.<Name>.<height|width|depth|min_z|max_z|x|y|z> from world bounds; .textured = 1 when on M_FS_Textured with a texture. */
	bool GetObjectNumber(const FString& Name, const FString& Key, double& Out) const;
	int32 NumSpawnedObjects() const { return ObjectCount; }
	/** A texture this builder loaded for a textured material (nullptr if none). */
	UTexture2D* FindLoadedTexture(const FString& Name) const;

private:
	UMaterialInterface* GetMaterial(const FString& MatName);
	/** MID of M_FS_Textured for a textured material; nullptr (caller falls back to flat colour) when anything is missing. */
	UMaterialInstanceDynamic* MakeTexturedMaterial(const FString& MatName, const FFSAreaMaterial& M);
	void SpawnEnvironment(const FFSAreaEnv& Env);
	UPrimitiveComponent* SpawnObject(const FFSAreaObject& Obj);
	UPrimitiveComponent* SpawnPrism(const FFSAreaObject& Obj);
	void SetupCollision(UPrimitiveComponent* Comp, bool bCollide) const;

	FFSAreaDef Def;
	int32 ObjectCount = 0;

	UPROPERTY() TObjectPtr<USceneComponent> Root;
	UPROPERTY() TMap<FString, TObjectPtr<UMaterialInterface>> MaterialCache;
	UPROPERTY() TMap<FString, TObjectPtr<UTexture2D>> TextureCache;
	TMap<FString, FLinearColor> TextureMeans;
	UPROPERTY() TMap<FString, TObjectPtr<UPrimitiveComponent>> NamedObjects;
	UPROPERTY() TMap<FString, TObjectPtr<AActor>> NamedActors;
	UPROPERTY() TArray<TObjectPtr<AActor>> SpawnedActors;
	UPROPERTY() TObjectPtr<APlayerStart> PlayerStartActor;
};
