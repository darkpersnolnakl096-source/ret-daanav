package com.panch.retdaanav.client;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.CubeListBuilder;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.model.geom.builders.PartDefinition;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** A model converted from Blockbench by tools/convert.py. */
public final class Geo {
    public record Track(int part, float[][] keys) { }

    public record Anim(float length, boolean loop, List<Track> tracks, List<Track> moves) { }

    public final int width, height;
    public final List<JsonObject> parts = new ArrayList<>();
    public final Map<String, Anim> anims = new HashMap<>();
    public final List<String> animNames = new ArrayList<>();

    private Geo(JsonObject json) {
        this.width = json.get("tw").getAsInt();
        this.height = json.get("th").getAsInt();
        for (JsonElement e : json.getAsJsonArray("parts")) {
            parts.add(e.getAsJsonObject());
        }
        for (JsonElement e : json.getAsJsonArray("anims")) {
            JsonObject a = e.getAsJsonObject();
            anims.put(a.get("name").getAsString(), new Anim(a.get("length").getAsFloat(),
                    !a.has("loop") || a.get("loop").getAsBoolean(), tracks(a, "tracks"), tracks(a, "moves")));
            animNames.add(a.get("name").getAsString());
        }
    }

    private static List<Track> tracks(JsonObject anim, String field) {
        List<Track> tracks = new ArrayList<>();
        if (!anim.has(field)) {
            return tracks;
        }
        for (JsonElement t : anim.getAsJsonArray(field)) {
            JsonArray keys = t.getAsJsonObject().getAsJsonArray("keys");
            float[][] values = new float[keys.size()][3];
            for (int i = 0; i < keys.size(); i++) {
                for (int c = 0; c < 3; c++) {
                    values[i][c] = keys.get(i).getAsJsonArray().get(c).getAsFloat();
                }
            }
            tracks.add(new Track(t.getAsJsonObject().get("part").getAsInt(), values));
        }
        return tracks;
    }

    public static Geo load(String name) {
        String path = "/assets/retdaanav/rd_models/" + name + ".json";
        try (InputStream in = Geo.class.getResourceAsStream(path);
             Reader reader = new InputStreamReader(in, StandardCharsets.UTF_8)) {
            return new Geo(JsonParser.parseReader(reader).getAsJsonObject());
        } catch (Exception e) {
            throw new IllegalStateException("Cannot read model " + path, e);
        }
    }

    private static float f(JsonArray a, int i) {
        return a.get(i).getAsFloat();
    }

    public LayerDefinition layer() {
        MeshDefinition mesh = new MeshDefinition();
        List<PartDefinition> made = new ArrayList<>();
        for (JsonObject part : parts) {
            CubeListBuilder cubes = CubeListBuilder.create();
            for (JsonElement e : part.getAsJsonArray("boxes")) {
                JsonArray b = e.getAsJsonArray();
                cubes.texOffs(b.get(0).getAsInt(), b.get(1).getAsInt())
                        .addBox(f(b, 2), f(b, 3), f(b, 4), f(b, 5), f(b, 6), f(b, 7));
            }
            JsonArray p = part.getAsJsonArray("pivot"), r = part.getAsJsonArray("rot");
            int parent = part.get("parent").getAsInt();
            PartDefinition owner = parent < 0 ? mesh.getRoot() : made.get(parent);
            made.add(owner.addOrReplaceChild(part.get("name").getAsString(), cubes,
                    PartPose.offsetAndRotation(f(p, 0), f(p, 1), f(p, 2), f(r, 0), f(r, 1), f(r, 2))));
        }
        return LayerDefinition.create(mesh, width, height);
    }

    /** The baked parts in the same order as in the file. */
    public ModelPart[] bind(ModelPart root) {
        ModelPart[] out = new ModelPart[parts.size()];
        for (int i = 0; i < out.length; i++) {
            int parent = parts.get(i).get("parent").getAsInt();
            out[i] = (parent < 0 ? root : out[parent]).getChild(parts.get(i).get("name").getAsString());
        }
        return out;
    }
}
