package com.nighthag.client.rig;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import java.util.ArrayList;
import java.util.List;
import org.joml.Vector3f;

// Which bones are hair or cloth, and what they must not pass through. Written by tools/build.py
public record LooseParts(List<Chain> chains, List<Capsule> body, List<Box> bed, float bedTurn) {
    private static final float PX = 1 / 16F;

    public record Chain(
        int[] bones,
        int parent,
        Vector3f root,
        Vector3f out,
        Vector3f start,
        float length,
        float radius,
        float bend,
        float fold
    ) {}

    public record Capsule(int bone, boolean arm, Vector3f from, Vector3f to, float radius) {}

    public record Box(Vector3f center, Vector3f half) {}

    static LooseParts parse(JsonObject json, RigModel model) {
        List<Chain> chains = new ArrayList<>();
        for (JsonElement e : json.getAsJsonArray("strands")) {
            JsonObject o = e.getAsJsonObject();
            JsonArray names = o.getAsJsonArray("bones");
            int[] bones = new int[names.size()];
            for (int i = 0; i < bones.length; i++) {
                bones[i] = model.bone(names.get(i).getAsString());
            }
            chains.add(
                new Chain(
                    bones,
                    model.parent[bones[0]],
                    vec(o, "root").mul(PX),
                    vec(o, "out"),
                    vec(o, "start"),
                    o.get("length").getAsFloat() * PX,
                    o.get("radius").getAsFloat() * PX,
                    o.get("bend").getAsFloat(),
                    (float) Math.toRadians(o.get("fold").getAsFloat())
                )
            );
        }
        List<Capsule> body = new ArrayList<>();
        for (JsonElement e : json.getAsJsonArray("body")) {
            JsonObject o = e.getAsJsonObject();
            String name = o.get("bone").getAsString();
            int bone = model.bone(name);
            Vector3f pivot = new Vector3f(model.pivot[bone * 3], model.pivot[bone * 3 + 1], model.pivot[bone * 3 + 2]);
            boolean arm = name.startsWith("arm_") || name.startsWith("forearm_") || name.startsWith("hand_");
            Vector3f from = vec(o, "from").mul(PX).add(pivot);
            Vector3f to = vec(o, "to").mul(PX).add(pivot);
            body.add(new Capsule(bone, arm, from, to, o.get("radius").getAsFloat() * PX));
        }
        List<Box> bed = new ArrayList<>();
        for (JsonElement e : json.getAsJsonArray("bed")) {
            JsonObject o = e.getAsJsonObject();
            bed.add(new Box(vec(o, "center").mul(PX), vec(o, "half").mul(PX)));
        }
        return new LooseParts(chains, body, bed, (float) Math.toRadians(json.get("bedTurn").getAsFloat()));
    }

    private static Vector3f vec(JsonObject o, String key) {
        JsonArray a = o.getAsJsonArray(key);
        return new Vector3f(a.get(0).getAsFloat(), a.get(1).getAsFloat(), a.get(2).getAsFloat());
    }
}
