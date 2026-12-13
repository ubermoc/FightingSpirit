#include "FSAreaBuilder.h"

#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "ImageUtils.h"
#include "Math/RandomStream.h"
#include "Math/Box2D.h"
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
#include "FSPropTarget.h"

DEFINE_LOG_CATEGORY_STATIC(LogFSArea, Log, All);

namespace
{
	constexpr float PlayerHalfHeight = 90.f;   // AFSCharacter capsule half height
	constexpr float SpawnLift = 2.f;           // spawn slightly above the ground

	// R69 (bugs): FJsonValue::AsNumber() silently returns 0 for any non-number element
	// (string / bool / null), so {"pos":[0,"5",0]} built at Y=0 with no error. R34 closed the
	// ABSENT-field version of this silent-zero class; this closes the malformed-ELEMENT version,
	// matching the file's existing strictness (mesh strings L232, ReadStringMap).
	bool ReadJsonNumber(const TSharedPtr<FJsonValue>& V, double& Out)
	{
		return V.IsValid() && V->Type == EJson::Number && V->TryGetNumber(Out);
	}

	bool ReadVec(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field, FVector& Out, FString& Err, const FString& Ctx, bool bRequired = true)
	{
		const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
		if (!Obj->TryGetArrayField(Field, Arr))
		{
			// R34 (bugs): a required field that is ABSENT must fail the parse like a wrong-length array does;
			// before, ReadVec stayed silent and the caller's OutError test passed, silently defaulting the
			// position to (0,0,0) - objects/spawns/cameras/player start landing at the world origin.
			if (bRequired) { Err = FString::Printf(TEXT("%s missing %s"), *Ctx, Field); }
			return false;
		}
		if (Arr->Num() != 3) { Err = FString::Printf(TEXT("%s.%s must have 3 numbers"), *Ctx, Field); return false; }
		double X, Y, Z;
		if (!ReadJsonNumber((*Arr)[0], X) || !ReadJsonNumber((*Arr)[1], Y) || !ReadJsonNumber((*Arr)[2], Z))
		{
			Err = FString::Printf(TEXT("%s.%s must have 3 numbers"), *Ctx, Field);
			return false;
		}
		Out = FVector(X, Y, Z);
		return true;
	}

	bool ReadColor(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field, FLinearColor& Out)
	{
		const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
		if (!Obj->TryGetArrayField(Field, Arr) || Arr->Num() < 3) { return false; }
		// R69 (bugs): reject non-number elements instead of reading them as 0 (black).
		double R, G, B, A = 1.0;
		if (!ReadJsonNumber((*Arr)[0], R) || !ReadJsonNumber((*Arr)[1], G) || !ReadJsonNumber((*Arr)[2], B)
			|| (Arr->Num() > 3 && !ReadJsonNumber((*Arr)[3], A))) { return false; }
		Out = FLinearColor(R, G, B, A);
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

	// ----- visuals overhaul: material extras, scatter -------------------------------------------

	bool ReadVec2(const TSharedPtr<FJsonValue>& V, FVector2D& Out)
	{
		const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
		if (!V.IsValid() || !V->TryGetArray(Arr) || Arr->Num() != 2) { return false; }
		// R69 (bugs): non-number elements are malformed, not 0 (ReadRange then reports a real error).
		double X, Y;
		if (!ReadJsonNumber((*Arr)[0], X) || !ReadJsonNumber((*Arr)[1], Y)) { return false; }
		Out = FVector2D(X, Y);
		return true;
	}

	bool ReadVec2Field(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field, FVector2D& Out)
	{
		return Obj->HasField(Field) && ReadVec2(Obj->TryGetField(Field), Out);
	}

	/** A number or a [min,max] pair. Returns false when absent; Err set when malformed. */
	bool ReadRange(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field, FVector2D& Out, FString& Err, const FString& Ctx)
	{
		const TSharedPtr<FJsonValue> V = Obj->TryGetField(Field);
		if (!V.IsValid()) { return false; }
		double N;
		if (V->TryGetNumber(N)) { Out = FVector2D(N, N); return true; }
		if (ReadVec2(V, Out)) { if (Out.X > Out.Y) { Swap(Out.X, Out.Y); } return true; }
		Err = FString::Printf(TEXT("%s.%s must be a number or [min,max]"), *Ctx, Field);
		return false;
	}

	bool ReadStringMap(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field, TMap<FString, FString>& Out, FString& Err, const FString& Ctx)
	{
		const TSharedPtr<FJsonObject>* M = nullptr;
		if (!Obj->HasField(Field)) { return true; }
		if (!Obj->TryGetObjectField(Field, M)) { Err = FString::Printf(TEXT("%s.%s must be an object"), *Ctx, Field); return false; }
		for (const TPair<FString, TSharedPtr<FJsonValue>>& P : (*M)->Values)
		{
			FString S;
			if (!P.Value.IsValid() || P.Value->Type != EJson::String || !P.Value->TryGetString(S)) { Err = FString::Printf(TEXT("%s.%s.%s must be a string"), *Ctx, Field, *P.Key); return false; }
			Out.Add(P.Key, S);
		}
		return true;
	}

	bool ParseMaterialExtras(const TSharedPtr<FJsonObject>& M, const FString& Key, FFSAreaMaterial& Mat, FString& Err)
	{
		const FString Ctx = TEXT("materials.") + Key;
		M->TryGetStringField(TEXT("shader"), Mat.Shader);
		Mat.Shader = Mat.Shader.ToLower();
		if (!Mat.Shader.IsEmpty() && !AFSAreaBuilder::ShaderMaterialPath(Mat.Shader))
		{
			Err = FString::Printf(TEXT("%s.shader '%s' must be ground|patch|foliage"), *Ctx, *Mat.Shader);
			return false;
		}
		M->TryGetStringField(TEXT("texture2"), Mat.Texture2);
		M->TryGetStringField(TEXT("macro_texture"), Mat.MacroTexture);
		// R67 (owner modernisation item 1): optional PBR maps for the albedo scan (M_FS_Textured only).
		M->TryGetStringField(TEXT("normal_texture"), Mat.NormalTexture);
		M->TryGetStringField(TEXT("roughness_texture"), Mat.RoughnessTexture);
		if ((!Mat.NormalTexture.IsEmpty() || !Mat.RoughnessTexture.IsEmpty()) && Mat.Texture.IsEmpty())
		{
			Err = FString::Printf(TEXT("%s normal_texture/roughness_texture need a 'texture' (M_FS_Textured path)"), *Ctx);
			return false;
		}
		for (const FString* T : { &Mat.Texture2, &Mat.MacroTexture, &Mat.NormalTexture, &Mat.RoughnessTexture })
		{
			if (!T->IsEmpty() && AFSAreaBuilder::TextureFilePath(*T).IsEmpty())
			{
				Err = FString::Printf(TEXT("%s texture '%s' must be a plain name like T_Wood"), *Ctx, **T);
				return false;
			}
		}
		ReadFloat(M, TEXT("tiling2_cm"), Mat.Tiling2Cm);
		ReadFloat(M, TEXT("detail_blend"), Mat.DetailBlend);
		ReadFloat(M, TEXT("macro_cm"), Mat.MacroCm);
		ReadFloat(M, TEXT("edge_softness"), Mat.EdgeSoftness);
		if (Mat.Tiling2Cm <= 1.f || Mat.MacroCm <= 1.f)
		{
			Err = Ctx + TEXT(": tiling2_cm and macro_cm must be > 1 cm");
			return false;
		}
		const TSharedPtr<FJsonObject>* Colors = nullptr;
		if (M->TryGetObjectField(TEXT("colors"), Colors))
		{
			ReadColor(*Colors, TEXT("sun"), Mat.ColorSun);
			ReadColor(*Colors, TEXT("mid"), Mat.ColorMid);
			ReadColor(*Colors, TEXT("dark"), Mat.ColorDark);
		}
		M->TryGetBoolField(TEXT("native"), Mat.bNative);
		return ReadStringMap(M, TEXT("slots"), Mat.Slots, Err, Ctx);
	}

	bool ParseRegion(const TSharedPtr<FJsonObject>& R, const FString& Ctx, FFSScatterRegion& Out, FString& Err)
	{
		if (!R->TryGetStringField(TEXT("type"), Out.Type)) { Err = Ctx + TEXT(" missing type"); return false; }
		Out.Type = Out.Type.ToLower();
		ReadFloat(R, TEXT("yaw"), Out.Yaw);
		ReadFloat(R, TEXT("width"), Out.Width);
		if (Out.Type == TEXT("rect") || Out.Type == TEXT("ellipse"))
		{
			if (!ReadVec2Field(R, TEXT("center"), Out.Center) || !ReadVec2Field(R, TEXT("size"), Out.Size))
			{
				Err = Ctx + TEXT(" (rect/ellipse) needs center [x,y] and size [w,h]");
				return false;
			}
			if (Out.Size.X <= 0.0 || Out.Size.Y <= 0.0) { Err = Ctx + TEXT(".size must be > 0"); return false; }
			return true;
		}
		if (Out.Type == TEXT("polygon") || Out.Type == TEXT("line"))
		{
			const TArray<TSharedPtr<FJsonValue>>* Pts = nullptr;
			if (R->TryGetArrayField(TEXT("points"), Pts))
			{
				for (const TSharedPtr<FJsonValue>& P : *Pts)
				{
					FVector2D V;
					if (!ReadVec2(P, V)) { Err = Ctx + TEXT(".points must be [[x,y],...]"); return false; }
					Out.Points.Add(V);
				}
			}
			const int32 Need = Out.Type == TEXT("polygon") ? 3 : 2;
			if (Out.Points.Num() < Need) { Err = FString::Printf(TEXT("%s (%s) needs >= %d points"), *Ctx, *Out.Type, Need); return false; }
			if (Out.Type == TEXT("line") && Out.Width <= 0.f) { Err = Ctx + TEXT(".width must be > 0"); return false; }
			return true;
		}
		if (Out.Type == TEXT("rows"))
		{
			if (!ReadVec2Field(R, TEXT("start"), Out.Start) || !ReadVec2Field(R, TEXT("end"), Out.End))
			{
				Err = Ctx + TEXT(" (rows) needs start [x,y] and end [x,y]");
				return false;
			}
			R->TryGetNumberField(TEXT("count"), Out.Count);
			ReadFloat(R, TEXT("spacing"), Out.Spacing);
			ReadFloat(R, TEXT("step"), Out.Step);
			ReadFloat(R, TEXT("jitter"), Out.Jitter);
			if (Out.Count < 1 || Out.Step <= 1.f || FVector2D::Distance(Out.Start, Out.End) < 1.0)
			{
				Err = Ctx + TEXT(" (rows) needs count >= 1, step > 1 cm and start != end");
				return false;
			}
			return true;
		}
		Err = FString::Printf(TEXT("%s unknown region type '%s' (rect|ellipse|polygon|line|rows)"), *Ctx, *Out.Type);
		return false;
	}

	bool ParseScatter(const TSharedPtr<FJsonObject>& S, const FString& Ctx, FFSScatter& Out, FString& Err)
	{
		S->TryGetStringField(TEXT("name"), Out.Name);
		const TArray<TSharedPtr<FJsonValue>>* Meshes = nullptr;
		if (S->TryGetArrayField(TEXT("meshes"), Meshes))
		{
			for (const TSharedPtr<FJsonValue>& V : *Meshes)
			{
				FString P;
				if (V->Type != EJson::String || !V->TryGetString(P) || !P.StartsWith(TEXT("/"))) { Err = Ctx + TEXT(".meshes must be asset paths (\"/Game/...\")"); return false; }
				Out.Meshes.Add(P);
			}
		}
		if (Out.Meshes.Num() == 0) { Err = Ctx + TEXT(" needs a non-empty meshes array"); return false; }
		const TArray<TSharedPtr<FJsonValue>>* Weights = nullptr;
		if (S->TryGetArrayField(TEXT("weights"), Weights))
		{
			for (const TSharedPtr<FJsonValue>& V : *Weights) { Out.Weights.Add(FMath::Max(0.f, (float)V->AsNumber())); }
			if (Out.Weights.Num() != Out.Meshes.Num()) { Err = Ctx + TEXT(".weights must match meshes"); return false; }
		}
		// region: "region" object, or a top-level "rows" object as shorthand for {"type":"rows",...}
		const TSharedPtr<FJsonObject>* R = nullptr;
		if (S->TryGetObjectField(TEXT("region"), R))
		{
			if (!ParseRegion(*R, Ctx + TEXT(".region"), Out.Region, Err)) { return false; }
		}
		else if (S->TryGetObjectField(TEXT("rows"), R))
		{
			TSharedPtr<FJsonObject> Copy = MakeShared<FJsonObject>(**R);
			Copy->SetStringField(TEXT("type"), TEXT("rows"));
			if (!ParseRegion(Copy, Ctx + TEXT(".rows"), Out.Region, Err)) { return false; }
		}
		else { Err = Ctx + TEXT(" needs a region (or rows)"); return false; }

		const TArray<TSharedPtr<FJsonValue>>* Excl = nullptr;
		if (S->TryGetArrayField(TEXT("exclude"), Excl))
		{
			for (int32 i = 0; i < Excl->Num(); ++i)
			{
				const TSharedPtr<FJsonObject>* E = nullptr;
				const FString ECtx = FString::Printf(TEXT("%s.exclude[%d]"), *Ctx, i);
				if (!(*Excl)[i]->TryGetObject(E)) { Err = ECtx + TEXT(" must be an object"); return false; }
				FFSScatterRegion Ex;
				if (!ParseRegion(*E, ECtx, Ex, Err)) { return false; }
				if (Ex.Type == TEXT("rows")) { Err = ECtx + TEXT(" cannot be rows"); return false; }
				Out.Exclude.Add(Ex);
			}
		}
		ReadFloat(S, TEXT("density"), Out.Density);
		S->TryGetNumberField(TEXT("count"), Out.Count);
		if (Out.Region.Type != TEXT("rows") && Out.Density <= 0.f && Out.Count <= 0)
		{
			Err = Ctx + TEXT(" needs density (per m2) > 0 or count > 0");
			return false;
		}
		if (!ReadRange(S, TEXT("scale"), Out.Scale, Err, Ctx) && !Err.IsEmpty()) { return false; }
		if (!ReadRange(S, TEXT("height"), Out.Height, Err, Ctx) && !Err.IsEmpty()) { return false; }
		if (Out.Scale.X <= 0.0) { Err = Ctx + TEXT(".scale must be > 0"); return false; }
		FVector2D Cull = FVector2D::ZeroVector;
		if (ReadRange(S, TEXT("cull_distance"), Cull, Err, Ctx))
		{
			// a single number = end distance; instances fade from 80% of it (no popping at the edge)
			Out.CullEnd = Cull.Y;
			Out.CullStart = Cull.X == Cull.Y ? Cull.Y * 0.8 : Cull.X;
		}
		else if (!Err.IsEmpty()) { return false; }
		ReadFloat(S, TEXT("scale_z_jitter"), Out.ScaleZJitter);
		S->TryGetBoolField(TEXT("yaw_random"), Out.bYawRandom);
		ReadFloat(S, TEXT("tilt_max"), Out.TiltMax);
		ReadFloat(S, TEXT("z_offset"), Out.ZOffset);
		S->TryGetBoolField(TEXT("align_to_ground"), Out.bAlignToGround);
		S->TryGetNumberField(TEXT("seed"), Out.Seed);
		ReadFloat(S, TEXT("tint_jitter"), Out.TintJitter);
		ReadFloat(S, TEXT("dry_jitter"), Out.DryJitter);
		S->TryGetBoolField(TEXT("cast_shadow"), Out.bCastShadow);
		S->TryGetStringField(TEXT("mat"), Out.Mat);
		return ReadStringMap(S, TEXT("slots"), Out.Slots, Err, Ctx);
	}
}

// ---------------------------------------------------------------------------
// Scatter placement (pure, deterministic)
// ---------------------------------------------------------------------------

namespace
{
	FVector2D Rotate2D(const FVector2D& V, float Deg)
	{
		const double R = FMath::DegreesToRadians((double)Deg);
		const double C = FMath::Cos(R), S = FMath::Sin(R);
		return FVector2D(V.X * C - V.Y * S, V.X * S + V.Y * C);
	}

	double PolylineLength(const TArray<FVector2D>& P)
	{
		double L = 0.0;
		for (int32 i = 1; i < P.Num(); ++i) { L += FVector2D::Distance(P[i - 1], P[i]); }
		return L;
	}

	double SegmentDistance(const FVector2D& P, const FVector2D& A, const FVector2D& B)
	{
		const FVector2D AB = B - A;
		const double Len2 = AB.SizeSquared();
		const double T = Len2 > 0.0 ? FMath::Clamp(FVector2D::DotProduct(P - A, AB) / Len2, 0.0, 1.0) : 0.0;
		return FVector2D::Distance(P, A + AB * T);
	}
}

double FFSScatterRegion::Area() const
{
	if (Type == TEXT("rect")) { return Size.X * Size.Y; }
	if (Type == TEXT("ellipse")) { return PI * Size.X * Size.Y * 0.25; }
	if (Type == TEXT("polygon"))
	{
		double A = 0.0;
		for (int32 i = 0, j = Points.Num() - 1; i < Points.Num(); j = i++) { A += Points[j].X * Points[i].Y - Points[i].X * Points[j].Y; }
		return FMath::Abs(A) * 0.5;
	}
	if (Type == TEXT("line")) { return PolylineLength(Points) * Width; }
	return 0.0;
}

bool FFSScatterRegion::Contains(const FVector2D& P) const
{
	if (Type == TEXT("rect") || Type == TEXT("ellipse"))
	{
		const FVector2D L = Rotate2D(P - Center, -Yaw);
		const double HX = Size.X * 0.5, HY = Size.Y * 0.5;
		if (Type == TEXT("rect")) { return FMath::Abs(L.X) <= HX && FMath::Abs(L.Y) <= HY; }
		return FMath::Square(L.X / HX) + FMath::Square(L.Y / HY) <= 1.0;
	}
	if (Type == TEXT("polygon"))
	{
		bool bIn = false;   // even-odd ray cast
		for (int32 i = 0, j = Points.Num() - 1; i < Points.Num(); j = i++)
		{
			const FVector2D& A = Points[i];
			const FVector2D& B = Points[j];
			if ((A.Y > P.Y) != (B.Y > P.Y) && P.X < (B.X - A.X) * (P.Y - A.Y) / (B.Y - A.Y) + A.X) { bIn = !bIn; }
		}
		return bIn;
	}
	if (Type == TEXT("line"))
	{
		for (int32 i = 1; i < Points.Num(); ++i)
		{
			if (SegmentDistance(P, Points[i - 1], Points[i]) <= Width * 0.5) { return true; }
		}
		return false;
	}
	return false;
}

FBox2D FFSScatterRegion::Bounds() const
{
	FBox2D B(ForceInit);
	if (Type == TEXT("rect") || Type == TEXT("ellipse"))
	{
		const FVector2D H = Size * 0.5;
		for (const FVector2D& C : { FVector2D(-H.X, -H.Y), FVector2D(H.X, -H.Y), FVector2D(H.X, H.Y), FVector2D(-H.X, H.Y) })
		{
			B += Center + Rotate2D(C, Yaw);
		}
		return B;
	}
	if (Type == TEXT("rows"))
	{
		const FVector2D D = (End - Start).GetSafeNormal();
		const FVector2D N(-D.Y, D.X);
		const FVector2D Off = N * (Spacing * FMath::Max(0, Count - 1));
		for (const FVector2D& C : { Start, End, Start + Off, End + Off }) { B += C; }
		return B.ExpandBy(Jitter);
	}
	for (const FVector2D& P : Points) { B += P; }
	return Type == TEXT("line") ? B.ExpandBy(Width * 0.5) : B;
}

int32 FFSScatterPlacer::TargetCount(const FFSScatter& S)
{
	int64 N = 0;
	if (S.Region.Type == TEXT("rows"))
	{
		const double Len = FVector2D::Distance(S.Region.Start, S.Region.End);
		N = (int64)S.Region.Count * ((int64)FMath::FloorToInt(Len / S.Region.Step) + 1);
	}
	else if (S.Count > 0) { N = S.Count; }
	else { N = FMath::RoundToInt64((double)S.Density * S.Region.Area() / 10000.0); }
	return (int32)FMath::Clamp<int64>(N, 0, FFSScatter::MaxInstancesPerEntry);
}

void FFSScatterPlacer::Place(const FFSScatter& S, TArray<FFSScatterInstance>& Out)
{
	Out.Reset();
	const int32 N = TargetCount(S);
	if (N <= 0 || S.Meshes.Num() == 0) { return; }
	FRandomStream Rng(S.Seed);
	float WeightSum = 0.f;
	for (int32 i = 0; i < S.Meshes.Num(); ++i) { WeightSum += S.Weights.IsValidIndex(i) ? S.Weights[i] : 1.f; }

	// Every candidate draws ALL of its random attributes before the inside/exclusion test, so adding an
	// exclusion zone only removes instances: the survivors keep identical positions, rotations and sizes.
	auto Emit = [&](const FVector2D& P, const FVector2D& Jit)
	{
		FFSScatterInstance I;
		const FVector2D Pos = P + Jit;
		I.Rotation.Yaw = S.bYawRandom ? Rng.FRandRange(0.f, 360.f) : 0.f;
		I.Rotation.Pitch = Rng.FRandRange(-1.f, 1.f) * S.TiltMax;
		I.Rotation.Roll = Rng.FRandRange(-1.f, 1.f) * S.TiltMax;
		I.ScaleT = Rng.FRand();
		I.ZStretch = 1.f + Rng.FRandRange(-1.f, 1.f) * S.ScaleZJitter;
		I.Tint = Rng.FRandRange(-1.f, 1.f) * S.TintJitter;
		I.Dry = Rng.FRand() * S.DryJitter;
		float Pick = Rng.FRand() * WeightSum;
		I.MeshIndex = S.Meshes.Num() - 1;
		for (int32 m = 0; m < S.Meshes.Num(); ++m)
		{
			Pick -= S.Weights.IsValidIndex(m) ? S.Weights[m] : 1.f;
			if (Pick < 0.f) { I.MeshIndex = m; break; }
		}
		I.Location = FVector(Pos.X, Pos.Y, S.ZOffset);
		if (S.Region.Type != TEXT("rows") && S.Region.Type != TEXT("line") && !S.Region.Contains(Pos)) { return; }
		for (const FFSScatterRegion& E : S.Exclude) { if (E.Contains(Pos)) { return; } }
		if (Out.Num() < FFSScatter::MaxInstancesPerEntry) { Out.Add(I); }
	};

	const FFSScatterRegion& R = S.Region;
	if (R.Type == TEXT("rows"))
	{
		const FVector2D D = (R.End - R.Start).GetSafeNormal();
		const FVector2D Nrm(-D.Y, D.X);
		const double Len = FVector2D::Distance(R.Start, R.End);
		const int32 PerRow = FMath::FloorToInt(Len / R.Step) + 1;
		for (int32 Row = 0; Row < R.Count; ++Row)
		{
			for (int32 k = 0; k < PerRow; ++k)
			{
				const FVector2D P = R.Start + D * (k * (double)R.Step) + Nrm * (Row * (double)R.Spacing);
				const FVector2D Jit(Rng.FRandRange(-1.f, 1.f) * R.Jitter, Rng.FRandRange(-1.f, 1.f) * R.Jitter);
				Emit(P, Jit);
			}
		}
		return;
	}
	if (R.Type == TEXT("line"))
	{
		const double Len = PolylineLength(R.Points);
		for (int32 i = 0; i < N; ++i)
		{
			double At = (i + Rng.FRand()) / N * Len;
			const float Lateral = Rng.FRandRange(-0.5f, 0.5f) * R.Width;
			for (int32 s = 1; s < R.Points.Num(); ++s)
			{
				const double SegLen = FVector2D::Distance(R.Points[s - 1], R.Points[s]);
				if (At <= SegLen || s == R.Points.Num() - 1)
				{
					const FVector2D D = (R.Points[s] - R.Points[s - 1]).GetSafeNormal();
					const FVector2D P = R.Points[s - 1] + D * FMath::Min(At, SegLen);
					Emit(P, FVector2D(-D.Y, D.X) * Lateral);
					break;
				}
				At -= SegLen;
			}
		}
		return;
	}
	// rect / ellipse / polygon: stratified jittered grid over the bounds, cell = sqrt(area / N),
	// so coverage is even (no clumped holes) while every point is still randomised in its cell.
	const FBox2D B = R.Bounds();
	const double Cell = FMath::Sqrt(R.Area() / N);
	if (Cell <= 0.0) { return; }
	const int32 NX = FMath::Max(1, FMath::CeilToInt(B.GetSize().X / Cell));
	const int32 NY = FMath::Max(1, FMath::CeilToInt(B.GetSize().Y / Cell));
	for (int32 y = 0; y < NY; ++y)
	{
		for (int32 x = 0; x < NX; ++x)
		{
			const FVector2D P = B.Min + FVector2D((x + Rng.FRand()) * Cell, (y + Rng.FRand()) * Cell);
			Emit(P, FVector2D::ZeroVector);
		}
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

bool FFSAreaEnv::Number(const FString& Key, double& Out) const
{
	// R66: scenario measure keys for the lighting env (area rounds pin their tuned values).
	if (Key == TEXT("sun_pitch")) { Out = SunPitch; return true; }
	if (Key == TEXT("sun_yaw")) { Out = SunYaw; return true; }
	if (Key == TEXT("sun_intensity")) { Out = SunIntensity; return true; }
	if (Key == TEXT("sun_source_angle")) { Out = SunSourceAngle; return true; }
	if (Key == TEXT("sun_source_soft_angle")) { Out = SunSourceSoftAngle; return true; }
	if (Key == TEXT("sun_shadow_amount")) { Out = SunShadowAmount; return true; }
	if (Key == TEXT("sky_intensity")) { Out = SkyIntensity; return true; }
	if (Key == TEXT("skylight_indirect_intensity")) { Out = SkylightIndirectIntensity; return true; }
	if (Key == TEXT("fog_density")) { Out = FogDensity; return true; }
	if (Key == TEXT("exposure_ev")) { Out = ExposureEV; return true; }
	return false;
}

bool FFSAreaDef::Parse(const FString& Json, FFSAreaDef& Out, FString& OutError)
{
	Out = FFSAreaDef();
	// R34 (bugs): Parse owns OutError; a stale value from an earlier call used to trip the
	// "!OutError.IsEmpty()" guards in the camera/object/spawn loops (optional-rot path).
	OutError.Reset();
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
		ReadFloat(E, TEXT("sun_source_angle"), Out.Env.SunSourceAngle);
		ReadFloat(E, TEXT("sun_source_soft_angle"), Out.Env.SunSourceSoftAngle);
		ReadFloat(E, TEXT("sun_shadow_amount"), Out.Env.SunShadowAmount);
		ReadFloat(E, TEXT("sky_intensity"), Out.Env.SkyIntensity);
		ReadFloat(E, TEXT("skylight_indirect_intensity"), Out.Env.SkylightIndirectIntensity);
		ReadColor(E, TEXT("sky_luminance"), Out.Env.SkyLuminance);
		ReadFloat(E, TEXT("sky_multi_scatter"), Out.Env.SkyMultiScatter);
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
			(*M)->TryGetStringField(TEXT("texture"), Mat.Texture);
			ReadFloat(*M, TEXT("tiling_cm"), Mat.TilingCm);
			if (!Mat.Texture.IsEmpty() && AFSAreaBuilder::TextureFilePath(Mat.Texture).IsEmpty())
			{
				OutError = FString::Printf(TEXT("materials.%s.texture '%s' must be a plain name like T_Wood"), *Pair.Key, *Mat.Texture);
				return false;
			}
			if (Mat.TilingCm <= 1.f)
			{
				OutError = FString::Printf(TEXT("materials.%s.tiling_cm must be > 1 cm"), *Pair.Key);
				return false;
			}
			if (!ParseMaterialExtras(*M, Pair.Key, Mat, OutError)) { return false; }
			Out.Materials.Add(Pair.Key, Mat);
		}
	}

	const TSharedPtr<FJsonObject>* PS = nullptr;
	if (Root->TryGetObjectField(TEXT("player_start"), PS))
	{
		if (!ReadVec(*PS, TEXT("pos"), Out.PlayerStartPos, OutError, TEXT("player_start"))) { return false; }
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
			if (!ReadVec(*C, TEXT("pos"), Cam.Pos, OutError, TEXT("cameras.") + Pair.Key)) { return false; }
			if (ReadVec(*C, TEXT("rot"), Rot, OutError, TEXT("cameras.") + Pair.Key, /*bRequired=*/false)) { Cam.Rot = VecToRot(Rot); }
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
			if (!ReadVec(*O, TEXT("pos"), Obj.Pos, OutError, Ctx)) { return false; }
			if (ReadVec(*O, TEXT("rot"), Rot, OutError, Ctx, /*bRequired=*/false)) { Obj.Rot = VecToRot(Rot); }
			if (!ReadVec(*O, TEXT("size"), Obj.Size, OutError, Ctx)) { return false; }
			if (!OutError.IsEmpty()) { return false; }
			(*O)->TryGetStringField(TEXT("mat"), Obj.Mat);
			if (Obj.Mat.StartsWith(TEXT("/"))) { Obj.Mesh = Obj.Mat; }   // asset-path mat = content mesh override (see FFSAreaObject::Mesh)
			(*O)->TryGetBoolField(TEXT("collide"), Obj.bCollide);
			(*O)->TryGetNumberField(TEXT("gas_target"), Obj.GasTarget);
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
			(*S)->TryGetStringField(TEXT("mesh"), Spawn.Mesh);
			if (!ReadVec(*S, TEXT("pos"), Spawn.Pos, OutError, Ctx)) { return false; }
			ReadFloat(*S, TEXT("yaw"), Spawn.Yaw);
			if (!OutError.IsEmpty()) { return false; }
			Out.Spawns.Add(Spawn);
		}
	}

	const TArray<TSharedPtr<FJsonValue>>* Scatter = nullptr;
	if (Root->TryGetArrayField(TEXT("scatter"), Scatter))
	{
		for (int32 i = 0; i < Scatter->Num(); ++i)
		{
			const TSharedPtr<FJsonObject>* S = nullptr;
			const FString Ctx = FString::Printf(TEXT("scatter[%d]"), i);
			if (!(*Scatter)[i]->TryGetObject(S)) { OutError = Ctx + TEXT(" must be an object"); return false; }
			FFSScatter Entry;
			if (!ParseScatter(*S, Ctx, Entry, OutError)) { return false; }
			if (Entry.Name.IsEmpty()) { Entry.Name = FString::Printf(TEXT("Scatter_%d"), i); }
			Out.Scatter.Add(Entry);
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
UTexture2D* AFSAreaBuilder::FindLoadedTexture(const FString& Name) const
{
	const TObjectPtr<UTexture2D>* T = TextureCache.Find(Name);
	return T ? T->Get() : nullptr;
}

const TCHAR* AFSAreaBuilder::TexturedMaterialPath() { return TEXT("/Game/Materials/M_FS_Textured.M_FS_Textured"); }

const TCHAR* AFSAreaBuilder::ShaderMaterialPath(const FString& Shader)
{
	if (Shader == TEXT("ground")) { return TEXT("/Game/Materials/M_FS_Ground.M_FS_Ground"); }
	if (Shader == TEXT("patch")) { return TEXT("/Game/Materials/M_FS_Patch.M_FS_Patch"); }
	if (Shader == TEXT("foliage")) { return TEXT("/Game/Materials/M_FS_Foliage.M_FS_Foliage"); }
	return nullptr;
}

FString AFSAreaBuilder::TextureFilePath(const FString& Name)
{
	if (Name.IsEmpty() || Name.Len() > 64) { return FString(); }
	for (const TCHAR C : Name)
	{
		if (!FChar::IsAlnum(C) && C != TEXT('_')) { return FString(); }   // no paths, dots or traversal
	}
	return FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Textures"), Name + TEXT(".png"));
}

FLinearColor AFSAreaBuilder::TextureTint(const FLinearColor& TargetMean, const FLinearColor& TextureMeanLinear)
{
	constexpr float MinMean = 1e-3f;   // a ~black texture cannot be tinted up to a colour: leave it white
	constexpr float MaxTint = 8.f;     // HDR headroom; a 1k albedo mean below 1/8 of the target is a data error
	auto Ch = [](float Target, float Mean) { return Mean < MinMean ? 1.f : FMath::Clamp(Target / Mean, 0.f, MaxTint); };
	return FLinearColor(Ch(TargetMean.R, TextureMeanLinear.R), Ch(TargetMean.G, TextureMeanLinear.G), Ch(TargetMean.B, TextureMeanLinear.B), 1.f);
}

UTexture2D* AFSAreaBuilder::LoadTilingTexture(const FString& Name, UObject* Outer, FLinearColor& OutMeanLinear, bool bLinear)
{
	OutMeanLinear = FLinearColor::Black;
	const FString Path = TextureFilePath(Name);
	FImage Img;
	if (Path.IsEmpty() || !FImageUtils::LoadImage(*Path, Img))
	{
		UE_LOG(LogFSArea, Warning, TEXT("Texture '%s' not loadable (%s)"), *Name, *Path);
		return nullptr;
	}
	if (Img.Format != ERawImageFormat::BGRA8 || Img.SizeX <= 0 || Img.SizeY <= 0 || Img.NumSlices != 1)
	{
		UE_LOG(LogFSArea, Warning, TEXT("Texture '%s' must be an 8-bit RGB(A) PNG (format %d, %dx%d)"), *Name, (int32)Img.Format, Img.SizeX, Img.SizeY);
		return nullptr;
	}

	// Linear working copy: the mean and the box-filtered mips are computed in linear light (averaging sRGB
	// bytes would darken every mip and shift the distant colour away from the calibrated mean). bLinear
	// (normal/roughness maps, R67) skips the sRGB decode: their bytes are already data, not colour.
	auto ToLinear = [bLinear](const FColor& C)
	{
		return bLinear ? FLinearColor(C.R / 255.f, C.G / 255.f, C.B / 255.f, 1.f) : FLinearColor(C);
	};
	int32 W = Img.SizeX, H = Img.SizeY;
	const FColor* Src = reinterpret_cast<const FColor*>(Img.RawData.GetData());
	TArray<FLinearColor> Lin;
	Lin.SetNumUninitialized(W * H);
	FLinearColor Sum = FLinearColor(0.f, 0.f, 0.f, 0.f);
	for (int32 i = 0; i < W * H; ++i) { Lin[i] = ToLinear(Src[i]); Sum += Lin[i]; }
	OutMeanLinear = Sum / static_cast<float>(W * H);
	OutMeanLinear.A = 1.f;

	UTexture2D* Tex = NewObject<UTexture2D>(Outer ? Outer : GetTransientPackage(), NAME_None, RF_Transient);
	FTexturePlatformData* PD = new FTexturePlatformData();
	PD->SizeX = W;
	PD->SizeY = H;
	PD->SetNumSlices(1);
	PD->PixelFormat = PF_B8G8R8A8;
	Tex->SetPlatformData(PD);
	Tex->bNotOfflineProcessed = true;

	auto AddMip = [PD](int32 MW, int32 MH, const FColor* Data)
	{
		FTexture2DMipMap* Mip = new FTexture2DMipMap(MW, MH, 1);
		PD->Mips.Add(Mip);
		Mip->BulkData.Lock(LOCK_READ_WRITE);
		void* Dst = Mip->BulkData.Realloc(static_cast<int64>(MW) * MH * sizeof(FColor));
		FMemory::Memcpy(Dst, Data, static_cast<int64>(MW) * MH * sizeof(FColor));
		Mip->BulkData.Unlock();
	};
	// mip bytes: albedo path re-encodes linear -> sRGB; bLinear keeps raw bytes (no colour encoding)
	auto ToMipByte = [bLinear](const FLinearColor& C)
	{
		if (bLinear)
		{
			auto Ch = [](float V) { return static_cast<uint8>(FMath::Clamp(V * 255.f + 0.5f, 0.f, 255.f)); };
			return FColor(Ch(C.R), Ch(C.G), Ch(C.B), 255);
		}
		return C.ToFColor(true);
	};
	AddMip(W, H, Src);
	TArray<FColor> Bytes;
	while (W > 1 || H > 1)
	{
		const int32 NW = FMath::Max(1, W / 2), NH = FMath::Max(1, H / 2);
		TArray<FLinearColor> Next;
		Next.SetNumUninitialized(NW * NH);
		Bytes.SetNumUninitialized(NW * NH);
		for (int32 y = 0; y < NH; ++y)
		{
			for (int32 x = 0; x < NW; ++x)
			{
				const int32 x0 = FMath::Min(2 * x, W - 1), x1 = FMath::Min(2 * x + 1, W - 1);
				const int32 y0 = FMath::Min(2 * y, H - 1), y1 = FMath::Min(2 * y + 1, H - 1);
				const FLinearColor C = (Lin[y0 * W + x0] + Lin[y0 * W + x1] + Lin[y1 * W + x0] + Lin[y1 * W + x1]) * 0.25f;
				Next[y * NW + x] = C;
				Bytes[y * NW + x] = ToMipByte(C);
			}
		}
		AddMip(NW, NH, Bytes.GetData());
		Lin = MoveTemp(Next);
		W = NW;
		H = NH;
	}

	Tex->SRGB = !bLinear;
	Tex->AddressX = TA_Wrap;
	Tex->AddressY = TA_Wrap;
	Tex->Filter = TF_Trilinear;
	Tex->NeverStream = true;
	Tex->UpdateResource();
	return Tex;
}

UMaterialInstanceDynamic* AFSAreaBuilder::MakeTexturedMaterial(const FString& MatName, const FFSAreaMaterial& M)
{
	UMaterialInterface* Parent = LoadObject<UMaterialInterface>(nullptr, TexturedMaterialPath());
	if (!Parent)
	{
		UE_LOG(LogFSArea, Warning, TEXT("%s missing (run Content/Data/make_textured_material.py); '%s' falls back to flat colour"), TexturedMaterialPath(), *MatName);
		return nullptr;
	}
	FLinearColor Mean;
	UTexture2D* Tex = GetTexture(M.Texture, Mean);
	if (!Tex) { return nullptr; }
	const FLinearColor Tint = TextureTint(M.Color, Mean);
	// R30: mat may carry an asset path ("/Game/..."); '/' is not safe inside an object name.
	FString SafeName = MatName;
	SafeName.ReplaceCharInline(TEXT('/'), TEXT('_'));
	UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Parent, this, FName(*(TEXT("MIDT_") + SafeName)));
	MID->SetTextureParameterValue(TEXT("BaseTexture"), Tex);
	MID->SetVectorParameterValue(TEXT("Tint"), Tint);
	MID->SetScalarParameterValue(TEXT("TileSize"), M.TilingCm);
	MID->SetScalarParameterValue(TEXT("Roughness"), M.Roughness);
	// R67 (owner modernisation item 1): optional PBR maps for the same scan. The strength/mix scalars are
	// the flat fallbacks: unbound maps leave them at the material default 0 (flat normal / scalar roughness).
	FLinearColor Mean2;
	if (!M.NormalTexture.IsEmpty())
	{
		if (UTexture2D* NTex = GetTexture(M.NormalTexture, Mean2, /*bLinear=*/true))
		{
			MID->SetTextureParameterValue(TEXT("NormalTexture"), NTex);
			MID->SetScalarParameterValue(TEXT("NormalStrength"), 1.f);
		}
	}
	FLinearColor Mean3;
	if (!M.RoughnessTexture.IsEmpty())
	{
		if (UTexture2D* RTex = GetTexture(M.RoughnessTexture, Mean3, /*bLinear=*/true))
		{
			MID->SetTextureParameterValue(TEXT("RoughnessTexture"), RTex);
			MID->SetScalarParameterValue(TEXT("RoughnessMix"), 1.f);
		}
	}
	UE_LOG(LogFSArea, Log, TEXT("Material '%s': texture %s%s%s tile %.0f cm, tint (%.3f, %.3f, %.3f) for mean (%.3f, %.3f, %.3f)"),
		*MatName, *M.Texture, M.NormalTexture.IsEmpty() ? TEXT("") : TEXT(" +normal"),
		M.RoughnessTexture.IsEmpty() ? TEXT("") : TEXT(" +rough"),
		M.TilingCm, Tint.R, Tint.G, Tint.B, M.Color.R, M.Color.G, M.Color.B);
	return MID;
}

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

	if (!Def_.Shader.IsEmpty())
	{
		if (UMaterialInstanceDynamic* Shaded = MakeShaderMaterial(MatName, Def_))
		{
			MaterialCache.Add(MatName, Shaded);
			return Shaded;
		}
	}
	if (!Def_.Texture.IsEmpty())
	{
		if (UMaterialInstanceDynamic* Textured = MakeTexturedMaterial(MatName, Def_))
		{
			MaterialCache.Add(MatName, Textured);
			return Textured;
		}
	}

	FString SafeName = MatName;
	SafeName.ReplaceCharInline(TEXT('/'), TEXT('_'));
	UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Base, this, FName(*(TEXT("MID_") + SafeName)));
	MID->SetVectorParameterValue(ColorParamName(), Def_.Color);
	MID->SetScalarParameterValue(TEXT("Roughness"), Def_.Roughness); // no-op if the parent lacks the parameter
	MaterialCache.Add(MatName, MID);
	return MID;
}

UTexture2D* AFSAreaBuilder::GetTexture(const FString& Name, FLinearColor& OutMean, bool bLinear)
{
	OutMean = FLinearColor::Black;
	if (Name.IsEmpty()) { return nullptr; }
	if (TObjectPtr<UTexture2D>* Cached = TextureCache.Find(Name))
	{
		OutMean = TextureMeans.FindRef(Name);
		return Cached->Get();
	}
	UTexture2D* Tex = LoadTilingTexture(Name, this, OutMean, bLinear);
	if (!Tex) { return nullptr; }
	TextureCache.Add(Name, Tex);
	TextureMeans.Add(Name, OutMean);
	return Tex;
}

UMaterialInstanceDynamic* AFSAreaBuilder::MakeShaderMaterial(const FString& MatName, const FFSAreaMaterial& M)
{
	const TCHAR* ParentPath = ShaderMaterialPath(M.Shader);
	UMaterialInterface* Parent = ParentPath ? LoadObject<UMaterialInterface>(nullptr, ParentPath) : nullptr;
	if (!Parent)
	{
		UE_LOG(LogFSArea, Warning, TEXT("Shader '%s' parent %s missing (run Content/Data/make_yard_materials.py); '%s' falls back"),
			*M.Shader, ParentPath ? ParentPath : TEXT("?"), *MatName);
		return nullptr;
	}
	FString SafeName = MatName;
	SafeName.ReplaceCharInline(TEXT('/'), TEXT('_'));
	UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Parent, this, FName(*(TEXT("MIDS_") + SafeName)));
	// Shared contract of M_FS_Ground / M_FS_Patch / M_FS_Foliage (make_yard_materials.py): unknown
	// parameters are no-ops on a parent that lacks them.
	FLinearColor Mean;
	FLinearColor Tint = M.Color;
	if (UTexture2D* Tex = GetTexture(M.Texture, Mean))
	{
		MID->SetTextureParameterValue(TEXT("BaseTexture"), Tex);
		Tint = TextureTint(M.Color, Mean);
	}
	FLinearColor Mean2 = Mean;
	if (UTexture2D* Tex2 = GetTexture(M.Texture2, Mean2)) { MID->SetTextureParameterValue(TEXT("DetailTexture"), Tex2); }
	else if (UTexture2D* Same = FindLoadedTexture(M.Texture)) { MID->SetTextureParameterValue(TEXT("DetailTexture"), Same); Mean2 = Mean; }
	// ground: the blended texture only modulates the macro colour ramp, normalised by its mean luminance
	auto Lum = [](const FLinearColor& C) { return 0.2126f * C.R + 0.7152f * C.G + 0.0722f * C.B; };
	const float DetailMean = FMath::Lerp(Lum(Mean), Lum(Mean2), FMath::Clamp(M.DetailBlend, 0.f, 1.f));
	MID->SetScalarParameterValue(TEXT("DetailMean"), DetailMean > 1e-3f ? DetailMean : 1.f);
	FLinearColor MeanM;
	const FString Macro = M.MacroTexture.IsEmpty() ? FString(TEXT("T_LawnMacro")) : M.MacroTexture;
	if (UTexture2D* TexM = GetTexture(Macro, MeanM)) { MID->SetTextureParameterValue(TEXT("MacroTexture"), TexM); }
	MID->SetVectorParameterValue(TEXT("Tint"), Tint);
	MID->SetVectorParameterValue(TEXT("Color"), M.Color);
	MID->SetVectorParameterValue(TEXT("ColorSun"), M.ColorSun);
	MID->SetVectorParameterValue(TEXT("ColorMid"), M.ColorMid);
	MID->SetVectorParameterValue(TEXT("ColorDark"), M.ColorDark);
	MID->SetScalarParameterValue(TEXT("TileSize"), M.TilingCm);
	MID->SetScalarParameterValue(TEXT("Tile2Size"), M.Tiling2Cm);
	MID->SetScalarParameterValue(TEXT("DetailBlend"), M.DetailBlend);
	MID->SetScalarParameterValue(TEXT("MacroSize"), M.MacroCm);
	MID->SetScalarParameterValue(TEXT("EdgeSoftness"), M.EdgeSoftness);
	MID->SetScalarParameterValue(TEXT("Roughness"), M.Roughness);
	UE_LOG(LogFSArea, Log, TEXT("Material '%s': shader %s texture '%s' detail '%s' macro '%s'"), *MatName, *M.Shader, *M.Texture, *M.Texture2, *Macro);
	return MID;
}

void AFSAreaBuilder::ApplyMeshMaterials(UMeshComponent* Comp, UStaticMesh* Mesh, const FString& MatKey, const TMap<FString, FString>* ExtraSlots, bool bForceNative, bool bAllowNative)
{
	if (!Comp || !Mesh) { return; }
	const FFSAreaMaterial* MD = Def.Materials.Find(MatKey);
	const bool bNative = bAllowNative && (bForceNative || (MD && MD->bNative));
	if (!bNative)
	{
		// R30: content meshes carry multiple material slots (NormalTree = bark + leaves); the per-object
		// calibrated tint applies to every slot (leaves left on WorldGridMaterial rendered black).
		UMaterialInterface* Mat = GetMaterial(MatKey);
		const int32 NumSlots = FMath::Max(Mesh->GetStaticMaterials().Num(), Mesh->GetNumSections(0));
		for (int32 Slot = 0; Slot < NumSlots; ++Slot) { Comp->SetMaterial(Slot, Mat); }
	}
	TMap<FString, FString> Slots;
	if (MD) { Slots.Append(MD->Slots); }
	if (ExtraSlots) { Slots.Append(*ExtraSlots); }
	for (const TPair<FString, FString>& P : Slots)
	{
		const int32 Index = Mesh->GetMaterialIndex(FName(*P.Key));
		if (Index == INDEX_NONE)
		{
			UE_LOG(LogFSArea, Warning, TEXT("Mesh %s has no material slot '%s' (slots override ignored)"), *Mesh->GetName(), *P.Key);
			continue;
		}
		Comp->SetMaterial(Index, GetMaterial(P.Value));
	}
}

void AFSAreaBuilder::SpawnScatter(const FFSScatter& S)
{
	TArray<FFSScatterInstance> Placed;
	FFSScatterPlacer::Place(S, Placed);
	const int32 Budget = MaxScatterInstancesTotal - TotalScatterInstances;
	if (Placed.Num() > Budget)
	{
		UE_LOG(LogFSArea, Warning, TEXT("Scatter '%s': %d instances over the global budget, truncated to %d"), *S.Name, Placed.Num(), FMath::Max(0, Budget));
		Placed.SetNum(FMath::Max(0, Budget));
	}
	ScatterCounts.FindOrAdd(S.Name) += 0;
	if (Placed.Num() == 0) { return; }

	UWorld* World = GetWorld();
	struct FMeshBucket
	{
		UStaticMesh* Mesh = nullptr;
		UHierarchicalInstancedStaticMeshComponent* Comp = nullptr;
		TArray<FTransform> Xf;
		TArray<float> Custom;
	};
	TArray<FMeshBucket> Buckets;
	Buckets.SetNum(S.Meshes.Num());
	for (int32 m = 0; m < S.Meshes.Num(); ++m)
	{
		Buckets[m].Mesh = LoadObject<UStaticMesh>(nullptr, *S.Meshes[m]);
		if (!Buckets[m].Mesh) { UE_LOG(LogFSArea, Warning, TEXT("Scatter '%s': mesh '%s' missing; its instances are skipped"), *S.Name, *S.Meshes[m]); }
	}

	FCollisionQueryParams Q(SCENE_QUERY_STAT(FSScatterGround), /*bTraceComplex=*/false);
	for (const FFSScatterInstance& I : Placed)
	{
		FMeshBucket& Bk = Buckets[I.MeshIndex];
		if (!Bk.Mesh) { continue; }
		const FBoxSphereBounds B = Bk.Mesh->GetBounds();
		float Uniform = FMath::Lerp((float)S.Scale.X, (float)S.Scale.Y, I.ScaleT);
		if (S.Height.Y > 0.0)
		{
			const float MeshH = FMath::Max(1.f, (float)B.BoxExtent.Z * 2.f);
			Uniform = FMath::Lerp((float)S.Height.X, (float)S.Height.Y, I.ScaleT) / MeshH;
		}
		const FVector Scale(Uniform, Uniform, Uniform * I.ZStretch);
		FVector Loc = I.Location;
		if (S.bAlignToGround && World)
		{
			FHitResult Hit;
			const FVector From(Loc.X, Loc.Y, 5000.0), To(Loc.X, Loc.Y, -5000.0);
			if (World->LineTraceSingleByChannel(Hit, From, To, ECC_WorldStatic, Q)) { Loc.Z += Hit.ImpactPoint.Z; }
		}
		// the mesh's lowest point sits on the ground (pivot-independent); z_offset sinks/raises it
		Loc.Z -= (B.Origin.Z - B.BoxExtent.Z) * Scale.Z;
		Bk.Xf.Add(FTransform(I.Rotation, Loc, Scale));
		Bk.Custom.Add(I.Tint);
		Bk.Custom.Add(I.Dry);
	}

	int32 Added = 0;
	for (int32 m = 0; m < Buckets.Num(); ++m)
	{
		FMeshBucket& Bk = Buckets[m];
		if (!Bk.Mesh || Bk.Xf.Num() == 0) { continue; }
		UHierarchicalInstancedStaticMeshComponent* H = NewObject<UHierarchicalInstancedStaticMeshComponent>(this, FName(*FString::Printf(TEXT("Scatter_%s_%d"), *S.Name, m)));
		H->SetMobility(EComponentMobility::Static);
		H->SetupAttachment(Root);
		H->SetStaticMesh(Bk.Mesh);
		H->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		H->SetCanEverAffectNavigation(false);
		H->SetCastShadow(S.bCastShadow);
		if (S.CullEnd > 0.f) { H->SetCullDistances((int32)S.CullStart, (int32)S.CullEnd); }
		H->NumCustomDataFloats = 2;
		ApplyMeshMaterials(H, Bk.Mesh, S.Mat, &S.Slots, S.Mat.IsEmpty());
		H->RegisterComponent();
		AddInstanceComponent(H);
		H->AddInstances(Bk.Xf, /*bShouldReturnIndices=*/false, /*bWorldSpace=*/true);
		const int32 N = H->GetInstanceCount();
		for (int32 i = 0; i < N && 2 * i + 1 < Bk.Custom.Num(); ++i)
		{
			H->SetCustomData(i, TArrayView<const float>(&Bk.Custom[2 * i], 2), /*bMarkRenderStateDirty=*/false);
		}
		H->MarkRenderStateDirty();
		Added += N;
	}
	ScatterCounts.FindOrAdd(S.Name) += Added;
	TotalScatterInstances += Added;
	UE_LOG(LogFSArea, Display, TEXT("Scatter '%s': %d instances (%d candidates, %d meshes)"), *S.Name, Added, FFSScatterPlacer::TargetCount(S), S.Meshes.Num());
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
		if (Obj.Shape == TEXT("prism") || !Obj.Name.IsEmpty() || !Obj.Mesh.IsEmpty())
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

	// Visuals overhaul: instanced scatter (grass tufts, crop rows, ...) after the geometry so
	// align_to_ground traces hit the ground/lawn colliders.
	for (const FFSScatter& S : Def.Scatter) { SpawnScatter(S); }

	// S6 (owner 2026-12-13): gas_target objects become GAS training props - an invisible hit proxy
	// at the object centre that the LightAttack sweep damages; the named visual is linked for the
	// hit wobble. FindNamedActor("<Name>") then resolves the prop for actor.<Name>.* scenario keys.
	for (const FFSAreaObject& Obj : Def.Objects)
	{
		if (Obj.GasTarget < 0.f || Obj.Name.IsEmpty()) { continue; }
		FActorSpawnParameters PP;
		PP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AFSPropTarget* Prop = World->SpawnActor<AFSPropTarget>(AFSPropTarget::StaticClass(), Obj.Pos, Obj.Rot, PP);
		if (!Prop) { UE_LOG(LogFSArea, Warning, TEXT("Object '%s': gas_target prop failed to spawn"), *Obj.Name); continue; }
		Prop->Setup(Obj.GasTarget, Obj.Size);
		if (const TObjectPtr<UPrimitiveComponent>* Vis = NamedObjects.Find(Obj.Name)) { Prop->SetVisualComponent(Vis->Get()); }
		NamedActors.Add(Obj.Name, Prop);
		SpawnedActors.Add(Prop);
		UE_LOG(LogFSArea, Display, TEXT("gas_target prop '%s' (health %g)"), *Obj.Name, Obj.GasTarget);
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
		// S9 step 1: optional per-spawn fighter mesh (swappable test fighter); a bad path keeps the default.
		if (!S.Mesh.IsEmpty())
		{
			USkeletalMesh* FighterMesh = LoadObject<USkeletalMesh>(nullptr, *S.Mesh);
			if (FighterMesh && Dummy->GetMesh())
			{
				Dummy->GetMesh()->SetSkeletalMeshAsset(FighterMesh);
			}
			else
			{
				UE_LOG(LogFSArea, Warning, TEXT("Spawn '%s': skeletal mesh '%s' failed to load; keeping the default fighter"), *S.Name, *S.Mesh);
			}
		}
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
	// R30: content mesh override first (mat carrying an asset path); fall back to the shape's engine
	// mesh when the asset is missing so a bad path degrades to a primitive instead of dropping the object.
	UStaticMesh* Mesh = nullptr;
	if (!Obj.Mesh.IsEmpty())
	{
		Mesh = LoadObject<UStaticMesh>(nullptr, *Obj.Mesh);
		if (!Mesh) { UE_LOG(LogFSArea, Warning, TEXT("Object '%s': mesh '%s' missing, falling back to shape %s"), *Obj.Name, *Obj.Mesh, *Obj.Shape); }
	}
	if (!Mesh) { Mesh = LoadObject<UStaticMesh>(nullptr, ShapeMeshPath(Obj.Shape)); }
	if (!Mesh) { UE_LOG(LogFSArea, Error, TEXT("Missing mesh for shape %s"), *Obj.Shape); return nullptr; }
	UStaticMeshComponent* Comp = NewObject<UStaticMeshComponent>(this, Obj.Name.IsEmpty() ? NAME_None : FName(*Obj.Name));
	// gas_target visuals wobble on a hit (AFSPropTarget), so they must be Movable: a registered
	// Static component refuses SetRelativeLocation in a game world (R51 bug). Everything else stays Static.
	Comp->SetMobility(Obj.GasTarget >= 0.f ? EComponentMobility::Movable : EComponentMobility::Static);
	Comp->SetupAttachment(Root);
	Comp->SetStaticMesh(Mesh);
	const FBoxSphereBounds B = Mesh->GetBounds();
	const FVector Base = B.BoxExtent * 2.0;
	const FVector Scale(Base.X > 1.0 ? Obj.Size.X / Base.X : 1.0, Base.Y > 1.0 ? Obj.Size.Y / Base.Y : 1.0, Base.Z > 1.0 ? Obj.Size.Z / Base.Z : 1.0);
	Comp->SetWorldTransform(FTransform(Obj.Rot, Obj.Pos - Obj.Rot.RotateVector(B.Origin * Scale), Scale));
	// Native / slot / single-tint material policy (native only for content meshes, not BasicShapes).
	const bool bContentMesh = !Obj.Mesh.IsEmpty() && !Mesh->GetPathName().StartsWith(TEXT("/Engine/"));
	ApplyMeshMaterials(Comp, Mesh, Obj.Mat, nullptr, /*bForceNative=*/false, /*bAllowNative=*/bContentMesh);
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
			L->SetLightSourceAngle(FMath::Max(Env.SunSourceAngle, 0.f));
			L->SetLightSourceSoftAngle(FMath::Max(Env.SunSourceSoftAngle, 0.f));
			L->SetShadowAmount(FMath::Clamp(Env.SunShadowAmount, 0.f, 1.f));
		}
		Sun->SetActorRotation(FRotator(Env.SunPitch, Env.SunYaw, 0.f));
		SpawnedActors.Add(Sun);
	}

	if (AActor* Sky = World->SpawnActor<AActor>(AActor::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, P))
	{
		USkyAtmosphereComponent* Atmo = NewObject<USkyAtmosphereComponent>(Sky, TEXT("SkyAtmosphere"));
		Atmo->SkyLuminanceFactor = Env.SkyLuminance;
		Atmo->SetMultiScatteringFactor(Env.SkyMultiScatter);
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
			S->SetIndirectLightingIntensity(Env.SkylightIndirectIntensity);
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
	if (Key == TEXT("instances") && ScatterCounts.Contains(Name))
	{
		Out = ScatterCounts.FindRef(Name);   // scatter entry: instances actually placed
		return true;
	}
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
	if (Key == TEXT("textured"))
	{
		// S8: 1 when slot 0 is an M_FS_Textured instance with a bound BaseTexture (not the flat-colour fallback).
		const UMaterialInstanceDynamic* MID = Cast<UMaterialInstanceDynamic>(Comp->GetMaterial(0));
		UTexture* Bound = nullptr;
		Out = (MID && MID->Parent && MID->Parent->GetPathName() == TexturedMaterialPath()
			&& MID->GetTextureParameterValue(FHashedMaterialParameterInfo(TEXT("BaseTexture")), Bound) && Bound) ? 1.0 : 0.0;
		return true;
	}
	if (Key == TEXT("pbr"))
	{
		// R68 (owner modernisation item 1): 1 when slot 0 is an M_FS_Textured instance with BOTH
		// NormalTexture and RoughnessTexture really bound. An unset param resolves to the engine
		// DefaultTexture, not null (R67 gotcha), so exclude it by name.
		const UMaterialInstanceDynamic* MID = Cast<UMaterialInstanceDynamic>(Comp->GetMaterial(0));
		bool bNorm = false, bRough = false;
		if (MID && MID->Parent && MID->Parent->GetPathName() == TexturedMaterialPath())
		{
			auto Binds = [MID](const TCHAR* Param)
			{
				UTexture* Tex = nullptr;
				return MID->GetTextureParameterValue(FHashedMaterialParameterInfo(Param), Tex)
					&& Tex && Tex->GetName() != TEXT("DefaultTexture");
			};
			bNorm = Binds(TEXT("NormalTexture"));
			bRough = Binds(TEXT("RoughnessTexture"));
		}
		Out = (bNorm && bRough) ? 1.0 : 0.0;
		return true;
	}
	return false;
}
