package com.nighthag.client.rig;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.logging.LogUtils;
import com.nighthag.NightHag;
import java.io.IOException;
import java.io.Reader;
import java.util.HashMap;
import java.util.Map;
import javax.annotation.Nullable;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.server.packs.resources.ResourceManagerReloadListener;
import org.slf4j.Logger;

// F3+T reloads these
public final class RigAssets implements ResourceManagerReloadListener {

    public static final RigAssets INSTANCE = new RigAssets();
    private static final Logger LOG = LogUtils.getLogger();

    @Nullable
    private RigModel model;

    @Nullable
    private LooseParts loose;

    private final Map<String, RigClip> clips = new HashMap<>();
    private int generation;

    private RigAssets() {}

    @Override
    public void onResourceManagerReload(ResourceManager manager) {
        model = null;
        clips.clear();
        generation++;
        try {
            model = RigModel.parse(read(manager, "rig/night_hag.geo.json"));
            loose = LooseParts.parse(read(manager, "rig/night_hag.loose.json"), model);
            JsonObject all = read(manager, "rig/night_hag.animation.json").getAsJsonObject("animations");
            for (Map.Entry<String, JsonElement> e : all.entrySet()) {
                String key = e.getKey().substring(e.getKey().lastIndexOf('.') + 1);
                clips.put(key, new RigClip(key, e.getValue().getAsJsonObject(), model));
            }
        } catch (IOException e) {
            LOG.error("Could not load the Night Hag model", e);
        }
    }

    private static JsonObject read(ResourceManager manager, String path) throws IOException {
        try (Reader r = manager.openAsReader(NightHag.id(path))) {
            return JsonParser.parseReader(r).getAsJsonObject();
        }
    }

    @Nullable
    public RigModel model() {
        return model;
    }

    @Nullable
    public LooseParts loose() {
        return loose;
    }

    public RigClip clip(String key) {
        return clips.get(key);
    }

    public int generation() {
        return generation;
    }
}
