# Kubernetes Assignment: Multi-Tier Architecture on Google Cloud (GKE)

## Project Deliverables & Links

*   **Code Repository URL**: [GitHub Repository Link](https://github.com/KamalNagarro/kubectl-assignment)
*   **Docker Hub Registry URL**: [Docker Hub Repository Link](https://hub.docker.com/r/11628220/gke-python-api)
*   **Screen Recording Verification Video**: [Screen Recording Walkthrough](https://nagarro-my.sharepoint.com/:v:/p/kamal_kumar/IQDLO2GOqlPbQ6VthwpHKbOOAXUQhr0aU8RCufnLPOem3_k?nav=eyJyZWZlcnJhbEluZm8iOnsicmVmZXJyYWxBcHAiOiJPbmVEcml2ZUZvckJ1c2luZXNzIiwicmVmZXJyYWxBcHBQbGF0Zm9ybSI6IldlYiIsInJlZmVycmFsTW9kZSI6InZpZXciLCJyZWZlcnJhbFZpZXciOiJNeUZpbGVzTGlua0NvcHkifX0&e=c3Uila)

---

This repository contains the complete implementation, containerization setup, and Kubernetes manifests for a 2-tier application deployed on **Google Kubernetes Engine (GKE)**.

---

## 1. Requirement Understanding

The task is to build, containerize, and deploy a robust multi-tier web application consisting of:
1. **Service API Tier**: A Python (Flask) microservice exposing an API endpoint (`/api/records`) that retrieves records from the database tier.
   - Run 4 replicas with rolling updates (`maxSurge: 1`, `maxUnavailable: 0`).
   - Self-healing using Kubernetes Liveness & Readiness probes.
   - Dynamic scaling with Horizontal Pod Autoscaler (HPA) targeting 70% CPU utilization.
   - Exposed externally using Ingress.
   - Configured via external ConfigMap and Secrets.
2. **Database Tier**: A PostgreSQL instance.
   - Pre-seeded with 5–10 records upon launch.
   - Data persistence using PersistentVolumeClaims (PVC).
   - Non-accessible outside the cluster.
   - Recovery after pod deletion.
3. **FinOps & Resource Tuning**:
   - Define CPU/Memory requests & limits for API tier.
   - Identify 3 cost-optimization opportunities.

---

## 2. Solution Overview & Architecture

```mermaid
graph TD
    User([External Client]) -->|HTTP| Ingress[GKE Ingress]
    Ingress -->|Route| AppService[App Service - ClusterIP]
    AppService -->|Load Balance| AppPod1[App Pod 1]
    AppService -->|Load Balance| AppPod2[App Pod 2]
    AppService -->|Load Balance| AppPod3[App Pod 3]
    AppService -->|Load Balance| AppPod4[App Pod 4]
    
    AppPod1 & AppPod2 & AppPod3 & AppPod4 -->|Env ConfigMap & Secret| Config[Config/Secrets]
    AppPod1 & AppPod2 & AppPod3 & AppPod4 -->|Query| DBService[DB Service - ClusterIP:5432]
    
    DBService --> DBDeployment[DB Pod - 1 Replica]
    DBDeployment -->|Mount PVC| PersistentVolume[(GCP Persistent Disk)]
    DBDeployment -->|Mount ConfigMap| InitSQL[init.sql - Seed Script]
```

- **Connection Pooling**: Implemented via Python `psycopg2.pool.SimpleConnectionPool` to reuse database connections, minimizing latency and connection overhead.
- **Config & Secrets Separation**: The database credentials and endpoints are injected dynamically into the container using Kubernetes `ConfigMaps` and `Secrets`.
- **Database Seeding**: Utilizing the official PostgreSQL image's dynamic init system, we mount our SQL seed schema and initial records config map into `/docker-entrypoint-initdb.d` to automatically populate the database.

---

## 3. Justification for the Resources Utilized

| Component | Resource | Request | Limit | Rationale |
| :--- | :--- | :--- | :--- | :--- |
| **Service API** | CPU | 100m | 250m | 100m provides smooth bootstrap; limits throttling under spike loads. |
| **Service API** | Memory | 128Mi | 256Mi | Flask and Gunicorn overhead is minimal (~30-50MB), leaving ample buffer. |
| **PostgreSQL** | CPU | 250m | 500m | Ensures transactions are processed instantly without lag. |
| **PostgreSQL** | Memory | 256Mi | 512Mi | Memory buffers allow caching queries and index lookups. |

---

## 4. FinOps: Cost Optimization Opportunities

1. **GKE Autopilot or Right-Sizing Nodes**:
   - Using GKE Autopilot automatically provisions nodes based on your Pods' requests. It eliminates paying for unused VM headroom, which can reduce waste by 30-40% compared to static standard clusters.
2. **Utilizing Spot VMs for the Stateless API Tier**:
   - Since the Service API Tier has 4 replicas, is stateless, and scales dynamically, we can utilize Google Cloud Spot VMs for the node pool. Spot VMs are up to 60-90% cheaper than regular VMs. If a Spot instance is reclaimed, Kubernetes self-healing and HPA schedule the replica onto another available node.
3. **Horizontal Pod Autoscaling (HPA) with Scale-Down Profile**:
   - Implementing HPA ensures that we only run 4 replicas (or scale up to 10) during active hours. Using a custom scale-down profile prevents rapid, unstable scaling (thrashing) while ensuring that resources are aggressively reclaimed when traffic subsides.

---

## 5. Deployment Instructions

### Step 5.1: Build and Push Docker Image
```bash
# Navigate to the app directory
cd app

# Build the Docker image
docker build -t 11628220/gke-python-api:v1.0.0 .

# Push the Docker image
docker push 11628220/gke-python-api:v1.0.0
```
*(Update `image: python:3.11-slim` in `k8s/app-deployment.yaml` with your actual image path before applying.)*

### Step 5.2: Deploy to GKE
1. **Connect to your GKE Cluster**:
   ```bash
   gcloud container clusters get-credentials <cluster-name> --region <region> --project <project-id>
   ```
2. **Apply Database Resources**:
   ```bash
   kubectl apply -f k8s/db-deployment.yaml
   ```
3. **Apply API Application Resources**:
   ```bash
   kubectl apply -f k8s/app-deployment.yaml
   ```

### Step 5.3: Verification Commands
- **Check all resources**:
  ```bash
  kubectl get all
  ```
- **Verify DB Persistence after deleting pod**:
  ```bash
  # Find PostgreSQL pod name
  kubectl get pods -l app=db-pod
  # Delete it
  kubectl delete pod -l app=db-pod
  # Verify it is recreated automatically
  kubectl get pods -l app=db-pod
  ```
- **Test the Endpoints**:
  ```bash
  # Find External IP of Ingress
  kubectl get ingress app-ingress
  # Curl the records endpoint
  curl http://<INGRESS_EXTERNAL_IP>/api/records (http://8.233.96.225/api/records)
  ```
