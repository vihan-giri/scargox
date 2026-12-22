// Same scene in C# / Unity style (counted, not compiled).
// NOTE: Unity scene objects, materials, prefabs and camera setup in
// the editor are NOT counted here - only this script.
using UnityEngine;
using System.Collections.Generic;

public class CoinWorld : MonoBehaviour {
    Transform player;
    List<Transform> coins = new List<Transform>();
    float yaw, vy, walk;
    int score;

    GameObject Box(Vector3 pos, Vector3 size, Color color) {
        var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
        go.transform.position = pos;
        go.transform.localScale = size;
        go.GetComponent<Renderer>().material.color = color;
        return go;
    }

    void Start() {
        var ground = Box(new Vector3(0, -0.5f, 0),
                         new Vector3(112, 1, 112), Color.green);
        for (int i = 0; i < 24; i++) {
            float x = Random.Range(-55f, 55f);
            float z = Random.Range(-55f, 55f);
            Box(new Vector3(x, 1.1f, z), new Vector3(0.45f, 2.2f, 0.45f),
                new Color(0.47f, 0.32f, 0.2f));
            var leaves = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            leaves.transform.position = new Vector3(x, 3.6f, z);
            leaves.transform.localScale = new Vector3(3, 4, 3);
            leaves.GetComponent<Renderer>().material.color =
                new Color(0.15f, 0.47f, 0.23f);
        }
        for (int i = 0; i < 12; i++) {
            var coin = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            coin.transform.position =
                new Vector3(Mathf.Sin(i * 0.9f) * 6, 1.15f, 6 + i * 5f);
            coin.transform.localScale = Vector3.one * 1.1f;
            coin.GetComponent<Renderer>().material.color = Color.yellow;
            coins.Add(coin.transform);
        }
        for (int i = 0; i < 5; i++) {
            float x = i % 2 == 0 ? 16f : -16f;
            Box(new Vector3(x, 2, 12 + i * 16), new Vector3(6, 4, 5),
                new Color(0.94f, 0.87f, 0.75f));
            Box(new Vector3(x, 4.8f, 12 + i * 16), new Vector3(6.6f, 1.6f, 5.6f),
                new Color(0.7f, 0.29f, 0.23f));
        }
        var body = new GameObject("Player");
        player = body.transform;
        Box(new Vector3(0, 1.38f, 0), new Vector3(0.72f, 0.88f, 0.42f),
            Color.red).transform.SetParent(player, false);
        var head = GameObject.CreatePrimitive(PrimitiveType.Sphere);
        head.transform.position = new Vector3(0, 2.18f, 0);
        head.transform.localScale = Vector3.one * 0.72f;
        head.GetComponent<Renderer>().material.color =
            new Color(0.96f, 0.76f, 0.59f);
        head.transform.SetParent(player, false);
        Camera.main.transform.position = new Vector3(0, 4.1f, -9.5f);
    }

    void Update() {
        float dt = Time.deltaTime;
        Vector3 move = Vector3.zero;
        if (Input.GetKey(KeyCode.W)) move += new Vector3(Mathf.Sin(yaw), 0, Mathf.Cos(yaw));
        if (Input.GetKey(KeyCode.S)) move -= new Vector3(Mathf.Sin(yaw), 0, Mathf.Cos(yaw));
        if (Input.GetKey(KeyCode.A)) move -= new Vector3(Mathf.Cos(yaw), 0, -Mathf.Sin(yaw));
        if (Input.GetKey(KeyCode.D)) move += new Vector3(Mathf.Cos(yaw), 0, -Mathf.Sin(yaw));
        if (move.magnitude > 0) {
            player.position += move.normalized * 7 * dt;
            yaw = Mathf.Atan2(move.x, move.z);
            player.rotation = Quaternion.Euler(0, yaw * Mathf.Rad2Deg, 0);
            walk += dt * 11;
        }
        if (Input.GetKeyDown(KeyCode.Space) && player.position.y <= 0)
            vy = 7.5f;
        vy -= 22 * dt;
        var p = player.position;
        p.y = Mathf.Max(0, p.y + vy * dt);
        player.position = p;
        foreach (var coin in coins) {
            if (coin.gameObject.activeSelf &&
                Vector3.Distance(coin.position, player.position) < 1.2f) {
                coin.gameObject.SetActive(false);
                score++;
            }
        }
        Camera.main.transform.position = player.position +
            new Vector3(-Mathf.Sin(yaw) * 9.5f, 4.1f, -Mathf.Cos(yaw) * 9.5f);
        Camera.main.transform.LookAt(player.position + Vector3.up * 1.6f);
    }

    void OnGUI() {
        GUI.Label(new Rect(18, 16, 300, 40), "SCORE " + score + "/12");
        GUI.Label(new Rect(18, Screen.height - 34, 400, 30),
                  "WASD MOVE  SPACE JUMP");
    }
}
