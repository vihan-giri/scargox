// Same scene in C++ with raylib (counted, not compiled here).
// Character from boxes, trees, houses, coins, WASD + jump + score.
#include "raylib.h"
#include <cmath>
#include <vector>
struct Coin { Vector3 pos; bool taken; };
int main() {
    InitWindow(960, 540, "Coin World");
    Vector3 player = {0, 0, 0};
    float yaw = 0, vy = 0, walk = 0;
    int score = 0;
    std::vector<Vector3> trees, houses;
    std::vector<Coin> coins;
    for (int i = 0; i < 24; i++)
        trees.push_back({(float)GetRandomValue(-55, 55), 0,
                         (float)GetRandomValue(-55, 55)});
    for (int i = 0; i < 12; i++)
        coins.push_back({{sinf(i * 0.9f) * 6, 1.15f, 6 + i * 5.0f}, false});
    for (int i = 0; i < 5; i++)
        houses.push_back({(i % 2 ? -16.0f : 16.0f), 0, 12 + i * 16.0f});
    Camera3D cam = {};
    cam.up = {0, 1, 0}; cam.fovy = 60;
    cam.projection = CAMERA_PERSPECTIVE;
    SetTargetFPS(60);
    while (!WindowShouldClose()) {
        float dt = GetFrameTime();
        Vector3 move = {0, 0, 0};
        if (IsKeyDown(KEY_W)) { move.x += sinf(yaw); move.z += cosf(yaw); }
        if (IsKeyDown(KEY_S)) { move.x -= sinf(yaw); move.z -= cosf(yaw); }
        if (IsKeyDown(KEY_A)) { move.x -= cosf(yaw); move.z += sinf(yaw); }
        if (IsKeyDown(KEY_D)) { move.x += cosf(yaw); move.z -= sinf(yaw); }
        float len = sqrtf(move.x * move.x + move.z * move.z);
        if (len > 0) {
            player.x += move.x / len * 7 * dt;
            player.z += move.z / len * 7 * dt;
            yaw = atan2f(move.x, move.z);
            walk += dt * 11;
        }
        if (IsKeyPressed(KEY_SPACE) && player.y <= 0) vy = 7.5f;
        vy -= 22 * dt; player.y += vy * dt;
        if (player.y < 0) { player.y = 0; vy = 0; }
        for (auto& c : coins) {
            float dx = c.pos.x - player.x, dz = c.pos.z - player.z;
            if (!c.taken && dx * dx + dz * dz < 1.4f && player.y < 2.2f) {
                c.taken = true; score++;
            }
        }
        cam.position = {player.x - sinf(yaw) * 9.5f, 4.1f + player.y,
                        player.z - cosf(yaw) * 9.5f};
        cam.target = {player.x, 1.6f + player.y, player.z};
        BeginDrawing();
        ClearBackground(SKYBLUE);
        BeginMode3D(cam);
        DrawPlane({0, 0, 0}, {112, 112}, GREEN);
        for (auto t : trees) {
            DrawCylinder({t.x, 0, t.z}, 0.25f, 0.25f, 2.2f, 8, BROWN);
            DrawCone({t.x, 1.9f, t.z}, 1.7f, 3.4f, 8, DARKGREEN);
            DrawCone({t.x, 3.4f, t.z}, 1.2f, 2.6f, 8, GREEN);
        }
        for (auto h : houses) {
            DrawCube({h.x, 2, h.z}, 6, 4, 5, BEIGE);
            DrawCone({h.x, 4, h.z}, 4.6f, 2.6f, 4, MAROON);
            DrawCube({h.x, 1.1f, h.z - 2.55f}, 1.1f, 2.2f, 0.15f, BROWN);
        }
        for (auto& c : coins)
            if (!c.taken) DrawSphere(c.pos, 0.55f, GOLD);
        float swing = sinf(walk) * 0.75f;
        DrawCube({player.x, player.y + 1.38f, player.z},
                 0.72f, 0.88f, 0.42f, RED);              // torso
        DrawSphere({player.x, player.y + 2.18f, player.z},
                   0.36f, BEIGE);                          // head
        DrawCube({player.x + 0.48f, player.y + 1.4f, player.z},
                 0.2f, 0.78f, 0.2f, RED);                  // arm
        DrawCube({player.x - 0.48f, player.y + 1.4f, player.z},
                 0.2f, 0.78f, 0.2f, RED);                  // arm
        DrawCube({player.x + 0.17f, player.y + 0.5f, player.z},
                 0.24f, 0.9f, 0.24f, DARKBLUE);            // leg
        DrawCube({player.x - 0.17f, player.y + 0.5f, player.z},
                 0.24f, 0.9f, 0.24f, DARKBLUE);            // leg
        EndMode3D();
        DrawText(TextFormat("SCORE %d/12", score), 18, 16, 28, WHITE);
        DrawText("WASD MOVE  SPACE JUMP", 18, 506, 18, WHITE);
        EndDrawing();
    }
    CloseWindow();
    return 0;
}
