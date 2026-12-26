package com.nighthag.client.rig;

import com.nighthag.client.rig.LooseParts.Capsule;
import com.nighthag.client.rig.LooseParts.Chain;
import net.minecraft.util.Mth;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import org.joml.Vector3f;

// Swings hair and cloth: chains of points hanging from the bones (verlet). Same steps as in tools/kit/native.c
public final class Strands {

    private static final float GRAVITY = 300 / 16F;
    private static final float DRAG = 0.16F;
    // most of the way the head goes, the hair goes along with it; only the rest makes it swing
    private static final float ALONG = 0.7F;
    private static final float FASTEST = 70 / 16F;
    private static final float STEP = 1 / 120F;
    private static final int MOST_STEPS = 16;
    private static final float TINY = 1e-5F;

    private final LooseParts parts;
    // everything in blocks, seen from her feet, but not turned with her
    private final float[][] now;
    private final float[][] old;
    private final float[] length;
    private final Vector3f[] root;
    private final Vector3f[] lastRoot;
    private final Vector3f[] way;
    private final Vector3f[] lastWay;
    private final float[][] body;
    private final float[][] lastBody;
    private final float[][] shape;
    private final float[][] bed;
    private boolean atBed;
    // the capsules a chain can reach at all
    private final int[] close;
    private int closeCount;
    private boolean fresh = true;

    private final float[] middle = new float[3];
    private final float[] middleOld = new float[3];

    public Strands(LooseParts parts) {
        this.parts = parts;
        int n = parts.chains().size();
        now = new float[n][];
        old = new float[n][];
        length = new float[n];
        root = vectors(n);
        lastRoot = vectors(n);
        way = vectors(n);
        lastWay = vectors(n);
        for (int i = 0; i < n; i++) {
            int points = parts.chains().get(i).bones().length + 1;
            now[i] = new float[points * 3];
            old[i] = new float[points * 3];
        }
        body = new float[parts.body().size()][7];
        lastBody = new float[body.length][7];
        shape = new float[body.length][7];
        close = new int[body.length];
        bed = new float[parts.bed().size()][8];
    }

    private static Vector3f[] vectors(int n) {
        Vector3f[] v = new Vector3f[n];
        for (int i = 0; i < n; i++) {
            v[i] = new Vector3f();
        }
        return v;
    }

    public void reset() {
        fresh = true;
    }

    // side: 1 with the bed where the clips have it, -1 for the mirrored scene, 0 without a bed
    public void setBed(int side, float turn) {
        atBed = side != 0;
        float a = parts.bedTurn() * side + turn;
        for (int i = 0; i < bed.length; i++) {
            Vector3f c = new Vector3f(parts.bed().get(i).center());
            c.x *= side;
            c.rotateY(turn);
            Vector3f h = parts.bed().get(i).half();
            bed[i] = new float[] { c.x, c.y, c.z, h.x, h.y, h.z, Mth.cos(a), Mth.sin(a) };
        }
    }

    // moved: how far she herself went since the last call
    public void step(Matrix4f[] bones, float turn, Vector3f moved, float seconds) {
        for (int i = 0; i < now.length; i++) {
            lastRoot[i].set(root[i]).sub(moved);
            lastWay[i].set(way[i]);
            for (int k = 0; k < now[i].length; k++) {
                now[i][k] -= moved.get(k % 3);
                old[i][k] -= moved.get(k % 3);
            }
        }
        for (int i = 0; i < body.length; i++) {
            for (int k = 0; k < 7; k++) {
                lastBody[i][k] = body[i][k] - (k < 6 ? moved.get(k % 3) : 0);
            }
        }
        read(bones, new Matrix4f().rotationY(turn));
        if (fresh) {
            fresh = false;
            hang();
        } else {
            run(Mth.clamp(Math.round(seconds / STEP), 1, MOST_STEPS), seconds);
        }
    }

    private void read(Matrix4f[] bones, Matrix4f turned) {
        Matrix4f m = new Matrix4f();
        for (int i = 0; i < root.length; i++) {
            Chain c = parts.chains().get(i);
            turned.mul(bones[c.parent()], m);
            m.transformPosition(c.root(), root[i]);
            m.transformDirection(c.start(), way[i]);
            float scale = way[i].length();
            way[i].div(scale);
            length[i] = c.length() * scale;
        }
        Vector3f v = new Vector3f();
        for (int i = 0; i < body.length; i++) {
            Capsule c = parts.body().get(i);
            turned.mul(bones[c.bone()], m);
            put(body[i], 0, m.transformPosition(c.from(), v));
            put(body[i], 3, m.transformPosition(c.to(), v));
            body[i][6] = c.radius() * m.transformDirection(v.set(1, 0, 0)).length();
        }
    }

    private static void put(float[] a, int at, Vector3f v) {
        a[at] = v.x;
        a[at + 1] = v.y;
        a[at + 2] = v.z;
    }

    private void hang() {
        for (int i = 0; i < now.length; i++) {
            for (int k = 0; k < now[i].length; k += 3) {
                put(now[i], k, new Vector3f(root[i]).sub(0, (k / 3F) * length[i], 0));
            }
            System.arraycopy(now[i], 0, old[i], 0, now[i].length);
            lastRoot[i].set(root[i]);
            lastWay[i].set(way[i]);
        }
        for (int i = 0; i < body.length; i++) {
            System.arraycopy(body[i], 0, lastBody[i], 0, 7);
        }
        run(60, 1);
    }

    private void run(int steps, float seconds) {
        float dt = seconds / steps;
        for (int s = 1; s <= steps; s++) {
            float a = (float) s / steps;
            for (int i = 0; i < shape.length; i++) {
                for (int k = 0; k < 7; k++) {
                    shape[i][k] = Mth.lerp(a, lastBody[i][k], body[i][k]);
                }
            }
            for (int i = 0; i < now.length; i++) {
                Chain c = parts.chains().get(i);
                swing(i, c, a, 1F / steps, dt);
                findClose(now[i], length[i] * c.bones().length + c.radius());
                for (int n = 0; n < 4; n++) {
                    pull(now[i], length[i], c.fold());
                    push(now[i], old[i], c.radius());
                }
                stretch(now[i], length[i]);
            }
        }
    }

    private void findClose(float[] p, float reach) {
        closeCount = 0;
        for (int i = 0; i < shape.length; i++) {
            float[] b = shape[i];
            float d = Mth.sqrt(Mth.square(p[0] - b[0]) + Mth.square(p[1] - b[1]) + Mth.square(p[2] - b[2]));
            float size = Mth.sqrt(Mth.square(b[3] - b[0]) + Mth.square(b[4] - b[1]) + Mth.square(b[5] - b[2]));
            if (d < reach + size + b[6]) {
                close[closeCount++] = i;
            }
        }
    }

    private void swing(int i, Chain c, float a, float part, float dt) {
        float[] p = now[i];
        float[] q = old[i];
        float len = length[i];
        Vector3f to = root[i];
        Vector3f from = lastRoot[i];
        for (int k = 0; k < 3; k++) {
            p[k] = q[k] = Mth.lerp(a, from.get(k), to.get(k));
            float go = (to.get(k) - from.get(k)) * part * ALONG;
            for (int j = k + 3; j < p.length; j += 3) {
                p[j] += go;
                q[j] += go;
            }
        }
        float keep = (float) Math.exp(-dt / DRAG);
        float fall = GRAVITY * dt * dt;
        float stiff = 1 - (float) Math.pow(1 - c.bend(), dt / STEP);
        float dx = Mth.lerp(a, lastWay[i].x, way[i].x);
        float dy = Mth.lerp(a, lastWay[i].y, way[i].y);
        float dz = Mth.lerp(a, lastWay[i].z, way[i].z);
        for (int j = 3; j < p.length; j += 3) {
            float vx = (p[j] - q[j]) * keep;
            float vy = (p[j + 1] - q[j + 1]) * keep;
            float vz = (p[j + 2] - q[j + 2]) * keep;
            float speed = Mth.sqrt(vx * vx + Math.max(vy, 0) * Math.max(vy, 0) + vz * vz);
            float slow = Math.min(1, (FASTEST * dt) / Math.max(speed, TINY));
            q[j] = p[j];
            q[j + 1] = p[j + 1];
            q[j + 2] = p[j + 2];
            p[j] += vx * slow;
            p[j + 1] += vy * slow;
            p[j + 2] += vz * slow;
            // it may fly around a bit, but it does not stay up
            p[j + 1] -= p[j + 1] > p[1] + 1 / 16F ? fall * 3 : fall;
            // every piece wants to go on where the last one pointed
            p[j] += (p[j - 3] + dx * len - p[j]) * stiff;
            p[j + 1] += (p[j - 2] + dy * len - p[j + 1]) * stiff;
            p[j + 2] += (p[j - 1] + dz * len - p[j + 2]) * stiff;
            dx = p[j] - p[j - 3];
            dy = p[j + 1] - p[j - 2];
            dz = p[j + 2] - p[j - 1];
            float d = Math.max(Mth.sqrt(dx * dx + dy * dy + dz * dz), TINY);
            dx /= d;
            dy /= d;
            dz /= d;
        }
    }

    // keeps the pieces as long as they are and out of sharp corners
    private static void pull(float[] p, float len, float fold) {
        for (int j = 3; j < p.length; j += 3) {
            float x = p[j] - p[j - 3];
            float y = p[j + 1] - p[j - 2];
            float z = p[j + 2] - p[j - 1];
            float d = Mth.sqrt(x * x + y * y + z * z);
            if (d < TINY) {
                continue;
            }
            float k = (d - len) / d;
            float mine = j == 3 ? k : k / 2;
            p[j] -= x * mine;
            p[j + 1] -= y * mine;
            p[j + 2] -= z * mine;
            if (j > 3) {
                p[j - 3] += (x * k) / 2;
                p[j - 2] += (y * k) / 2;
                p[j - 1] += (z * k) / 2;
            }
        }
        float cos = Mth.cos(fold);
        float sin = Mth.sin(fold);
        for (int j = 6; j < p.length; j += 3) {
            Vector3f a = new Vector3f(p[j - 3] - p[j - 6], p[j - 2] - p[j - 5], p[j - 1] - p[j - 4]);
            Vector3f b = new Vector3f(p[j] - p[j - 3], p[j + 1] - p[j - 2], p[j + 2] - p[j - 1]);
            float la = a.length();
            float lb = b.length();
            if (la < TINY || lb < TINY) {
                continue;
            }
            a.div(la);
            b.div(lb);
            float c = a.dot(b);
            if (c >= cos) {
                continue;
            }
            b.fma(-c, a);
            float side = b.length();
            if (side > 1e-4F) {
                a.mul(cos)
                    .fma(sin / side, b)
                    .mul(lb);
                p[j] = p[j - 3] + a.x;
                p[j + 1] = p[j - 2] + a.y;
                p[j + 2] = p[j - 1] + a.z;
            }
        }
    }

    // out of the body, the bed and the floor
    private void push(float[] p, float[] q, float radius) {
        for (int j = 3; j < p.length; j += 3) {
            pushOut(p, q, j, radius);
            p[j + 1] = Math.max(p[j + 1], radius);
        }
        for (int j = 3; j < p.length; j += 3) {
            for (int k = 0; k < 3; k++) {
                middle[k] = middleOld[k] = (p[j + k] + p[j + k - 3]) / 2;
            }
            float x = middle[0];
            float y = middle[1];
            float z = middle[2];
            pushOut(middle, middleOld, 0, radius);
            shift(p, q, j, middle[0] - x, middle[1] - y, middle[2] - z);
        }
    }

    private static void shift(float[] p, float[] q, int j, float x, float y, float z) {
        int first = j == 3 ? 3 : j - 3;
        float k = j == 3 ? 2 : 1;
        for (int i = first; i <= j; i += 3) {
            p[i] += x * k;
            p[i + 1] += y * k;
            p[i + 2] += z * k;
            q[i] += x * k;
            q[i + 1] += y * k;
            q[i + 2] += z * k;
        }
    }

    private void pushOut(float[] p, float[] q, int j, float radius) {
        for (int i = 0; i < closeCount; i++) {
            int b = close[i];
            outOfCapsule(p, q, j, shape[b], radius + shape[b][6], parts.body().get(b).arm());
        }
        if (atBed) {
            for (float[] b : bed) {
                outOfBox(p, q, j, b, radius);
            }
        }
    }

    private static void outOfCapsule(float[] p, float[] q, int j, float[] c, float r, boolean arm) {
        float ax = c[3] - c[0];
        float ay = c[4] - c[1];
        float az = c[5] - c[2];
        float x = p[j] - c[0];
        float y = p[j + 1] - c[1];
        float z = p[j + 2] - c[2];
        float l = ax * ax + ay * ay + az * az;
        float t = l > 1e-8F ? Mth.clamp((x * ax + y * ay + z * az) / l, 0, 1) : 0;
        x -= ax * t;
        y -= ay * t;
        z -= az * t;
        float d = x * x + y * y + z * z;
        if (d >= r * r || d < 1e-12F) {
            return;
        }
        if (arm && y > 0) {
            // hair slides off a raised arm instead of being carried by it
            float h = Mth.sqrt(x * x + z * z);
            float k = Mth.sqrt(r * r - y * y) - h;
            if (h < 1e-4F) {
                x = az;
                z = -ax;
                h = Mth.sqrt(x * x + z * z) + 1e-4F;
            }
            x *= k / h;
            y = 0;
            z *= k / h;
        } else {
            d = Mth.sqrt(d);
            float k = (r - d) / d;
            x *= k;
            y *= k;
            z *= k;
        }
        // both the point and where it came from, so being pushed does not make it fly
        p[j] += x;
        p[j + 1] += y;
        p[j + 2] += z;
        q[j] += x + (p[j] - q[j] - x) * 0.12F;
        q[j + 1] += y + (p[j + 1] - q[j + 1] - y) * 0.12F;
        q[j + 2] += z + (p[j + 2] - q[j + 2] - z) * 0.12F;
    }

    private static void outOfBox(float[] p, float[] q, int j, float[] b, float r) {
        float dx = p[j] - b[0];
        float dy = p[j + 1] - b[1];
        float dz = p[j + 2] - b[2];
        float x = dx * b[6] - dz * b[7];
        float z = dx * b[7] + dz * b[6];
        float inX = b[3] + r - Math.abs(x);
        float inY = b[4] + r - Math.abs(dy);
        float inZ = b[5] + r - Math.abs(z);
        if (inX <= 0 || inY <= 0 || inZ <= 0) {
            return;
        }
        // rather onto the blanket than out at the side
        if (dy > 0 && inY < Math.min(inX, inZ) + 2 / 16F) {
            p[j + 1] += inY;
        } else if (inX < inZ) {
            inX = Math.copySign(inX, x);
            p[j] += inX * b[6];
            p[j + 2] -= inX * b[7];
        } else {
            inZ = Math.copySign(inZ, z);
            p[j] += inZ * b[7];
            p[j + 2] += inZ * b[6];
        }
        for (int k = j; k < j + 3; k++) {
            q[k] += (p[k] - q[k]) * 0.3F;
        }
    }

    private static void stretch(float[] p, float len) {
        for (int j = 3; j < p.length; j += 3) {
            float x = p[j] - p[j - 3];
            float y = p[j + 1] - p[j - 2];
            float z = p[j + 2] - p[j - 1];
            float d = Mth.sqrt(x * x + y * y + z * z);
            if (d > TINY) {
                p[j] = p[j - 3] + (x / d) * len;
                p[j + 1] = p[j - 2] + (y / d) * len;
                p[j + 2] = p[j - 1] + (z / d) * len;
            }
        }
    }

    // turns the points back into bones
    public void place(Matrix4f[] bones, float turn, RigModel model) {
        Matrix3f m = new Matrix3f();
        Vector3f x = new Vector3f();
        Vector3f y = new Vector3f();
        Vector3f z = new Vector3f();
        Vector3f at = new Vector3f();
        for (int i = 0; i < now.length; i++) {
            Chain c = parts.chains().get(i);
            float scale = length[i] / c.length();
            float[] p = now[i];
            Matrix3f rest = across(new Vector3f(0, 1, 0), new Vector3f(c.out())).transpose();
            bones[c.parent()].transformDirection(c.out(), z);
            for (int k = 0; k < c.bones().length; k++) {
                int j = k * 3;
                int bone = c.bones()[k];
                y.set(p[j] - p[j + 3], p[j + 1] - p[j + 4], p[j + 2] - p[j + 5])
                    .normalize()
                    .rotateY(-turn);
                m.set(across(y, z));
                m.mul(rest).scale(scale);
                at.set(model.pivot[bone * 3], model.pivot[bone * 3 + 1], model.pivot[bone * 3 + 2]);
                m.transform(at);
                x.set(p[j], p[j + 1], p[j + 2])
                    .rotateY(-turn)
                    .sub(at);
                bones[bone].set(m).setTranslation(x);
            }
        }
    }

    // an orientation along y with z as close as possible to where it was. Changes z
    private static Matrix3f across(Vector3f y, Vector3f z) {
        z.fma(-z.dot(y), y).normalize();
        return new Matrix3f(new Vector3f(y).cross(z), y, z);
    }
}
