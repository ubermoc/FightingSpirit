#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/PlayerStart.h"
#include "FSAreaBuilder.generated.h"

class UStaticMesh;
class UMaterialInterface;
class UMaterialInstanceDynamic;
class UPrimitiveComponent;
class UMeshComponent;
class UTexture2D;
class AFSCharacter;

/** Parsed area file (docs/PLAN.md contract 3a). Units: cm, degrees, Z up, ground at Z = 0. */
struct FIGHTINGSPIRIT_API FFSAreaEnv
{
	float SunPitch = -35.f;
	float SunYaw = 225.f;
	float SunIntensity = 10.f;            // lux (UDirectionalLightComponent::Intensity)
	FLinearColor SunColor = FLinearColor(1.f, 0.95f, 0.88f);
	// Soft-shadow / shadow-strength knobs (optional; defaults = UDirectionalLightComponent engine defaults,
	// which the builder relied on before these existed, so existing areas are unchanged).
	float SunSourceAngle = 0.5357f;       // UDirectionalLightComponent::LightSourceAngle (deg; penumbra width)
	float SunSourceSoftAngle = 0.f;       // UDirectionalLightComponent::LightSourceSoftAngle (deg)
	float SunShadowAmount = 1.f;          // UDirectionalLightComponent::ShadowAmount (0..1; <1 lifts shadows)
	float SkyIntensity = 1.f;             // USkyLightComponent::Intensity (real-time captured atmosphere)
	// sky_intensity already drives the skylight's Intensity, so the separate skylight knob is its indirect
	// (GI bounce) multiplier: USkyLightComponent::IndirectLightingIntensity (engine default 1.0).
	float SkylightIndirectIntensity = 1.f;
	// R61 (top-10 #1 sky band, owner addendum A): SkyAtmosphere art-direction knobs. SkyLuminance is
	// USkyAtmosphereComponent::SkyLuminanceFactor (tints/brightens sky pixels only, NOT aerial perspective;
	// it does feed the captured skylight). White (engine default) keeps every existing area unchanged.
	FLinearColor SkyLuminance = FLinearColor::White;
	float SkyMultiScatter = 1.f;          // USkyAtmosphereComponent::SetMultiScatteringFactor (engine default 1.0)
	float FogDensity = 0.02f;
	float FogHeightFalloff = 0.2f;
	FLinearColor FogColor = FLinearColor(0.75f, 0.8f, 0.85f);
	float ExposureEV = 1.5f;              // manual-exposure EV100 (auto exposure off)

	/** R66: scenario measure key `env.<key>` (pure, unit-tested) so area rounds can pin their lighting. */
	bool Number(const FString& Key, double& Out) const;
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
	// R67 (owner modernisation item 1): optional PBR maps for the SAME scan as Texture, loaded sRGB-off.
	// NormalTexture = DX-convention tangent normal; RoughnessTexture = greyscale roughness. Both are sampled
	// with the albedo's triplanar UVs; absent = flat fallback (NormalStrength/RoughnessMix stay 0).
	FString NormalTexture;
	FString RoughnessTexture;

	// Visuals overhaul (owner 2026-12-13): optional parent shader. "" = flat / M_FS_Textured (above);
	// "ground" = M_FS_Ground (non-tiling lawn: two-scale texture blend x macro noise colour ramp);
	// "patch" = M_FS_Patch (irregular soft-edged dirt/wear patch on a plane, alpha from macro noise);
	// "foliage" = M_FS_Foliage (two-sided masked foliage; Tint x texture luminance, per-instance jitter).
	FString Shader;
	FString Texture2;                     // ground: second (detail) texture, blended with Texture
	float Tiling2Cm = 47.f;               // ground: world cm per detail tile (incommensurate with TilingCm)
	float DetailBlend = 0.45f;            // ground: 0 = only Texture, 1 = only Texture2
	FString MacroTexture;                 // ground/patch: greyscale noise PNG (default T_LawnMacro)
	float MacroCm = 2400.f;               // ground: world cm per macro-noise tile; patch: noise UV scale x100
	FLinearColor ColorSun = FLinearColor(0.275f, 0.356f, 0.085f);   // ground ramp, linear (#8fa252)
	FLinearColor ColorMid = FLinearColor(0.147f, 0.250f, 0.048f);   // (#6d8a3e)
	FLinearColor ColorDark = FLinearColor(0.080f, 0.144f, 0.027f);  // (#506a2e)
	float EdgeSoftness = 0.35f;           // patch: alpha ramp width (0..1 of the radius)
	// Native materials: for a mesh-path material key ("/Game/..."), keep the StaticMesh's own imported
	// slot materials instead of tinting every slot. Slots maps a mesh material-slot name to another
	// materials key (e.g. "roof_shingle" -> "roof"); it applies with or without Native.
	bool bNative = false;
	TMap<FString, FString> Slots;
};

/** Visuals overhaul: one 2D region of a scatter entry (all coordinates world cm, Z ignored). */
struct FIGHTINGSPIRIT_API FFSScatterRegion
{
	FString Type;                          // rect | ellipse | polygon | line | rows
	FVector2D Center = FVector2D::ZeroVector;   // rect/ellipse
	FVector2D Size = FVector2D(100.0, 100.0);   // rect: [w,h]; ellipse: diameters
	float Yaw = 0.f;                       // rect/ellipse rotation, degrees
	TArray<FVector2D> Points;              // polygon vertices / line polyline
	float Width = 50.f;                    // line: strip width (cm)
	// rows (crop rows): row 0 runs Start -> End; rows repeat every Spacing cm to the left of the
	// Start->End direction; plants every Step cm along each row with Jitter cm random offset.
	FVector2D Start = FVector2D::ZeroVector;
	FVector2D End = FVector2D(100.0, 0.0);
	int32 Count = 1;
	float Spacing = 60.f;
	float Step = 30.f;
	float Jitter = 0.f;

	double Area() const;                   // cm^2 (rows: 0)
	bool Contains(const FVector2D& P) const;
	FBox2D Bounds() const;
};

/** Visuals overhaul: a data-driven instanced scatter (grass, crop rows, flower beds, stones). */
struct FIGHTINGSPIRIT_API FFSScatter
{
	FString Name;
	TArray<FString> Meshes;                // StaticMesh asset paths; instances pick one by Weights
	TArray<float> Weights;                 // optional, same length as Meshes
	FFSScatterRegion Region;
	TArray<FFSScatterRegion> Exclude;
	float Density = 0.f;                   // instances per m^2 (ignored when Count > 0 or rows)
	int32 Count = 0;                       // exact candidate count (jittered grid), overrides Density
	FVector2D Scale = FVector2D(1.0, 1.0); // uniform scale range [min,max]
	FVector2D Height = FVector2D::ZeroVector;   // when > 0: target height range in cm (scale = h / mesh height)
	float ScaleZJitter = 0.f;              // extra independent Z stretch range +-
	bool bYawRandom = true;
	float TiltMax = 0.f;                   // degrees, random pitch/roll
	float ZOffset = 0.f;
	bool bAlignToGround = false;           // trace down onto colliding geometry
	int32 Seed = 1;
	float TintJitter = 0.f;                // per-instance brightness +- (custom data 0)
	float DryJitter = 0.f;                 // per-instance dry/yellow amount 0..x (custom data 1)
	float CullStart = 0.f;                 // cm, 0 = never
	float CullEnd = 0.f;
	bool bCastShadow = true;
	FString Mat;                           // optional materials key for all slots ("" = native)
	TMap<FString, FString> Slots;          // optional slot-name -> materials key overrides

	static constexpr int32 MaxInstancesPerEntry = 250000;
};

struct FIGHTINGSPIRIT_API FFSScatterInstance
{
	FVector Location = FVector::ZeroVector;    // Z = ZOffset (builder adds ground trace)
	FRotator Rotation = FRotator::ZeroRotator;
	float ScaleT = 0.f;                    // 0..1 position in the scale / height range
	float ZStretch = 1.f;
	int32 MeshIndex = 0;
	float Tint = 0.f;                      // -TintJitter..+TintJitter
	float Dry = 0.f;                       // 0..DryJitter
};

/** Pure, deterministic placement (unit-tested): same entry + seed -> identical instances. */
struct FIGHTINGSPIRIT_API FFSScatterPlacer
{
	static void Place(const FFSScatter& S, TArray<FFSScatterInstance>& Out);
	/** Candidate count before exclusion (density x area, count, or rows x plants). */
	static int32 TargetCount(const FFSScatter& S);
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
	TArray<FFSScatter> Scatter;            // visuals overhaul: optional top-level "scatter" array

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
	/** Visuals overhaul parents (Content/Data/make_yard_materials.py): shader "ground" / "patch" / "foliage". */
	static const TCHAR* ShaderMaterialPath(const FString& Shader);   // nullptr for "" / unknown
	/** Instances the builder placed for a scatter entry (0 when unknown). */
	int32 GetScatterInstanceCount(const FString& Name) const { return ScatterCounts.FindRef(Name); }
	int32 GetTotalScatterInstances() const { return TotalScatterInstances; }
	/** Global cap across all scatter entries (refcam render must stay responsive). */
	static constexpr int32 MaxScatterInstancesTotal = 400000;
	/** Content/Textures/<Name>.png; empty when Name is not a plain asset-style identifier ([A-Za-z0-9_]). */
	static FString TextureFilePath(const FString& Name);
	/** Tint that makes mean(texture) * Tint == TargetMean per channel (linear); white when the mean is ~black. */
	static FLinearColor TextureTint(const FLinearColor& TargetMean, const FLinearColor& TextureMeanLinear);
	/**
	 * Loads a tiling PNG as a transient UTexture2D with a full box-filtered mip chain (wrap addressing)
	 * and returns its mean colour. bLinear loads normal/roughness maps (SRGB off, mips averaged in raw
	 * bytes); the default false is the sRGB albedo path. nullptr when the file is missing or unreadable.
	 */
	static UTexture2D* LoadTilingTexture(const FString& Name, UObject* Outer, FLinearColor& OutMeanLinear, bool bLinear = false);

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
	/** MID of a shader parent (ground/patch/foliage); nullptr when the parent asset is missing. */
	UMaterialInstanceDynamic* MakeShaderMaterial(const FString& MatName, const FFSAreaMaterial& M);
	/** Cached runtime PNG texture (Content/Textures/<Name>.png) + its mean colour (bLinear: raw, sRGB off). */
	UTexture2D* GetTexture(const FString& Name, FLinearColor& OutMean, bool bLinear = false);
	/** Applies native / slot / single-material policy to a mesh component's slots. */
	void ApplyMeshMaterials(UMeshComponent* Comp, UStaticMesh* Mesh, const FString& MatKey, const TMap<FString, FString>* ExtraSlots, bool bForceNative, bool bAllowNative = true);
	void SpawnScatter(const FFSScatter& S);
	void SpawnEnvironment(const FFSAreaEnv& Env);
	UPrimitiveComponent* SpawnObject(const FFSAreaObject& Obj);
	UPrimitiveComponent* SpawnPrism(const FFSAreaObject& Obj);
	void SetupCollision(UPrimitiveComponent* Comp, bool bCollide) const;

	FFSAreaDef Def;
	int32 ObjectCount = 0;
	TMap<FString, int32> ScatterCounts;
	int32 TotalScatterInstances = 0;

	UPROPERTY() TObjectPtr<USceneComponent> Root;
	UPROPERTY() TMap<FString, TObjectPtr<UMaterialInterface>> MaterialCache;
	UPROPERTY() TMap<FString, TObjectPtr<UTexture2D>> TextureCache;
	TMap<FString, FLinearColor> TextureMeans;
	UPROPERTY() TMap<FString, TObjectPtr<UPrimitiveComponent>> NamedObjects;
	UPROPERTY() TMap<FString, TObjectPtr<AActor>> NamedActors;
	UPROPERTY() TArray<TObjectPtr<AActor>> SpawnedActors;
	UPROPERTY() TObjectPtr<APlayerStart> PlayerStartActor;
};
