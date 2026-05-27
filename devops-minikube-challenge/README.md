# DevOps Challenge - Python Flask Microservice on Kubernetes with Minikube

## 1. Objective

The goal of this challenge is to containerize a Python-based microservice and deploy it to a Kubernetes environment using Minikube.

This solution demonstrates:

- Docker containerization
- Minimal Python base image
- Non-root container execution
- Gunicorn as production WSGI server
- Kubernetes Deployment
- Kubernetes ClusterIP Service
- Resource requests and limits
- Liveness and readiness probes
- Local validation using `kubectl port-forward`
- Kubernetes-native logging for observability
- Optional NodePort access
- Bonus Ingress configuration using `devops.test`

---

## 2. Project Structure

```text
.
├── app.py
├── requirements.txt
├── Dockerfile
├── .dockerignore
├── README.md
└── k8s
    ├── base
    │   ├── 00-namespace.yaml
    │   ├── 10-deployment.yaml
    │   └── 20-service.yaml
    └── bonus
        ├── nodeport-service.yaml
        └── ingress.yaml
```

---

## 3. Application Overview

The application is a simple Python Flask microservice.

It exposes two endpoints:

```text
GET /
GET /health
```

The root endpoint returns a JSON response containing:

- A success message
- Runtime status
- The container / pod identifier
- The application environment

Example response:

```json
{
  "container_id": "devops-flask-xxxxxxxxxx-yyyyy",
  "environment": "production",
  "message": "DevOps Challenge Successful!",
  "status": "Running"
}
```

The health endpoint returns:

```json
{
  "status": "UP"
}
```

---

## 4. Dockerfile

The application is packaged using the following Dockerfile:

```dockerfile
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV APP_ENV=production
ENV PORT=8080

WORKDIR /app

RUN groupadd --system --gid 10001 appgroup \
    && useradd --system --uid 10001 --gid appgroup --home-dir /app appuser

COPY requirements.txt .

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY app.py .

RUN chown -R appuser:appgroup /app

USER appuser

EXPOSE 8080

CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "2", "--access-logfile", "-", "--error-logfile", "-", "app:app"]
```

---

## 5. Docker Image Design Choices

The selected base image is:

```text
python:3.12-slim
```

This image was chosen because:

- It is smaller than the full Python image.
- It is simpler and more compatible than Alpine for Python workloads.
- It provides a good balance between image size, compatibility, and maintainability.
- It is suitable for a lightweight Flask microservice.

Security-related choices:

- The container does not run as root.
- A dedicated Linux user named `appuser` is created.
- The application runs with UID `10001`.
- Gunicorn is used instead of the Flask development server.
- Logs are written to stdout and stderr.
- Python bytecode generation is disabled.

The container starts the application with Gunicorn:

```dockerfile
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "2", "--access-logfile", "-", "--error-logfile", "-", "app:app"]
```

This is more appropriate for production-like environments than using Flask’s built-in development server.

---

## 6. Kubernetes Resources

The Kubernetes manifests are located under:

```text
k8s/base/
```

The base Kubernetes resources are:

```text
00-namespace.yaml
10-deployment.yaml
20-service.yaml
```

The optional bonus resources are located under:

```text
k8s/bonus/
```

The bonus resources are:

```text
nodeport-service.yaml
ingress.yaml
```

---

## 7. Namespace

The application is deployed in a dedicated namespace:

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: devops-challenge
  labels:
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/audit: restricted
    pod-security.kubernetes.io/warn: restricted
```

Using a dedicated namespace keeps the application resources isolated and easier to manage.

---

## 8. Deployment

The Deployment runs two replicas of the Flask microservice.

Main characteristics:

- `replicas: 2`
- Container port `8080`
- CPU and memory requests
- CPU and memory limits
- Readiness probe on `/health`
- Liveness probe on `/health`
- Non-root security context
- Dropped Linux capabilities
- Read-only root filesystem
- RuntimeDefault seccomp profile

Resource configuration:

```yaml
resources:
  requests:
    cpu: 100m
    memory: 128Mi
  limits:
    cpu: 500m
    memory: 256Mi
```

The resource requests help Kubernetes schedule the Pod properly. The resource limits prevent the container from consuming too many resources.

Probe configuration:

```yaml
readinessProbe:
  httpGet:
    path: /health
    port: http
  initialDelaySeconds: 5
  periodSeconds: 10
  timeoutSeconds: 2
  failureThreshold: 3

livenessProbe:
  httpGet:
    path: /health
    port: http
  initialDelaySeconds: 15
  periodSeconds: 20
  timeoutSeconds: 2
  failureThreshold: 3
```

The readiness probe tells Kubernetes when the application is ready to receive traffic.

The liveness probe allows Kubernetes to restart the container if the application becomes unhealthy.

Security configuration:

```yaml
securityContext:
  runAsNonRoot: true
  runAsUser: 10001
  runAsGroup: 10001
  fsGroup: 10001
  seccompProfile:
    type: RuntimeDefault
```

Container security configuration:

```yaml
securityContext:
  allowPrivilegeEscalation: false
  readOnlyRootFilesystem: true
  capabilities:
    drop:
      - ALL
```

These settings reduce the privileges of the running container and follow common Kubernetes security best practices.

---

## 9. Service

The required Kubernetes Service is a `ClusterIP` Service.

```yaml
apiVersion: v1
kind: Service
metadata:
  name: devops-flask
  namespace: devops-challenge
spec:
  type: ClusterIP
  selector:
    app.kubernetes.io/name: devops-flask
  ports:
    - name: http
      port: 8080
      targetPort: http
      protocol: TCP
```

The Service exposes the application internally inside the Kubernetes cluster on port `8080`.

This satisfies the challenge requirement for an internal ClusterIP Service.

---

## 10. Minikube Setup

Minikube was used as the local Kubernetes environment.

Start Minikube:

```bash
minikube start --driver=docker
```

Verify Minikube status:

```bash
minikube status
```

Expected output:

```text
host: Running
kubelet: Running
apiserver: Running
kubeconfig: Configured
```

---

## 11. Build the Docker Image

The image was built directly inside the Minikube environment:

```bash
minikube image build -t devops-flask:1.0.0 .
```

Verify that the image exists in Minikube:

```bash
minikube image ls | grep devops-flask
```

Expected output:

```text
docker.io/library/devops-flask:1.0.0
```

The Kubernetes Deployment uses:

```yaml
image: devops-flask:1.0.0
imagePullPolicy: Never
```

`imagePullPolicy: Never` is used because the image is built locally inside Minikube and is not pulled from an external container registry.

---

## 12. Deploy the Application

Apply the Kubernetes manifests:

```bash
kubectl apply -f k8s/base/
```

Expected output:

```text
namespace/devops-challenge created
deployment.apps/devops-flask created
service/devops-flask created
```

Wait for the Deployment rollout:

```bash
kubectl rollout status deployment/devops-flask -n devops-challenge
```

Expected output:

```text
deployment "devops-flask" successfully rolled out
```

---

## 13. Verify Kubernetes Resources

Check all resources:

```bash
kubectl get all -n devops-challenge
```

Example output:

```text
NAME                                READY   STATUS    RESTARTS   AGE
pod/devops-flask-xxxxxxxxxx-aaaaa   1/1     Running   0          1m
pod/devops-flask-xxxxxxxxxx-bbbbb   1/1     Running   0          1m

NAME                   TYPE        CLUSTER-IP      EXTERNAL-IP   PORT(S)    AGE
service/devops-flask   ClusterIP   10.x.x.x        <none>        8080/TCP   1m

NAME                           READY   UP-TO-DATE   AVAILABLE   AGE
deployment.apps/devops-flask   2/2     2            2           1m
```

Check Pods:

```bash
kubectl get pods -n devops-challenge -o wide
```

Check Services:

```bash
kubectl get svc -n devops-challenge
```

Expected Service type:

```text
devops-flask   ClusterIP   ...   8080/TCP
```

---

## 14. Required Access and Verification using kubectl port-forward

The challenge requires using `kubectl port-forward` to access the application from the host machine.

The following command was used:

```bash
kubectl port-forward -n devops-challenge service/devops-flask 8080:8080
```

Example output:

```text
Forwarding from 127.0.0.1:8080 -> 8080
Forwarding from [::1]:8080 -> 8080
```

In another terminal, the application was tested with:

```bash
curl http://localhost:8080/
```

Successful response:

```json
{
  "container_id": "devops-flask-xxxxxxxxxx-yyyyy",
  "environment": "production",
  "message": "DevOps Challenge Successful!",
  "status": "Running"
}
```

The health endpoint was tested with:

```bash
curl http://localhost:8080/health
```

Successful response:

```json
{
  "status": "UP"
}
```

This validates that the application is running correctly inside Kubernetes and is reachable from the host machine through `kubectl port-forward`.

---

## 15. Monitoring & Observability Bonus

For the Monitoring & Observability bonus, I chose to use Kubernetes-native logging instead of adding extra components such as Prometheus, Grafana, or a logging sidecar.

The reason for this choice is that the application is a small microservice, and introducing a full monitoring stack would add unnecessary complexity for the scope of this challenge. A production-ready solution should not only add tools, but also choose the right level of complexity for the workload.

In this case, the application already runs through Gunicorn, which is configured to write access logs and error logs directly to stdout and stderr:

```dockerfile
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "2", "--access-logfile", "-", "--error-logfile", "-", "app:app"]
```

This is a Kubernetes-friendly logging pattern because containerized applications should emit logs to stdout and stderr. Kubernetes then makes those logs available through the standard `kubectl logs` command.

The logs can be inspected with:

```bash
kubectl logs -n devops-challenge deployment/devops-flask --tail=50
```

To generate traffic and verify logging, the following requests were executed:

```bash
curl http://localhost:8080/
curl http://localhost:8080/health
```

After these requests, the logs show HTTP access entries similar to:

```text
127.0.0.1 - - [26/May/2026:10:31:12 +0000] "GET / HTTP/1.1" 200 118 "-" "curl/8.x"
127.0.0.1 - - [26/May/2026:10:31:15 +0000] "GET /health HTTP/1.1" 200 16 "-" "curl/8.x"
```

This provides a simple but effective observability mechanism:

- Each incoming request is visible.
- HTTP methods and paths are logged.
- Response status codes are visible.
- Logs are accessible using native Kubernetes tooling.
- No additional infrastructure is required.

In addition to logging, the Deployment also defines readiness and liveness probes on the `/health` endpoint:

```yaml
readinessProbe:
  httpGet:
    path: /health
    port: http

livenessProbe:
  httpGet:
    path: /health
    port: http
```

These probes improve operational visibility and reliability:

- The readiness probe tells Kubernetes when the container is ready to receive traffic.
- The liveness probe allows Kubernetes to restart the container if the application becomes unhealthy.

This approach is intentionally lightweight and appropriate for the scope of the challenge. It demonstrates observability using built-in Kubernetes capabilities while avoiding unnecessary operational overhead.

---

## 16. Optional Access Method: NodePort

In addition to the required `kubectl port-forward` validation, a NodePort Service was added as an optional access method.

The NodePort Service is defined in:

```text
k8s/bonus/nodeport-service.yaml
```

Apply it with:

```bash
kubectl apply -f k8s/bonus/nodeport-service.yaml
```

Verify Services:

```bash
kubectl get svc -n devops-challenge
```

Expected output:

```text
NAME                    TYPE        CLUSTER-IP      EXTERNAL-IP   PORT(S)          AGE
devops-flask            ClusterIP   10.x.x.x        <none>        8080/TCP         ...
devops-flask-nodeport   NodePort    10.x.x.x        <none>        8080:30080/TCP   ...
```

Get the Minikube IP:

```bash
minikube ip
```

Test the NodePort endpoint:

```bash
curl http://$(minikube ip):30080/
```

Expected output:

```json
{
  "container_id": "devops-flask-xxxxxxxxxx-yyyyy",
  "environment": "production",
  "message": "DevOps Challenge Successful!",
  "status": "Running"
}
```

The NodePort Service is optional and does not replace the required ClusterIP Service or the required `kubectl port-forward` validation.

---

## 17. Bonus: Ingress Implementation

The bonus Ingress implementation maps the hostname:

```text
devops.test
```

to the internal ClusterIP Service:

```text
devops-flask
```

Enable the Minikube Ingress addon:

```bash
minikube addons enable ingress
```

Verify that the Ingress controller is running:

```bash
kubectl get pods -n ingress-nginx
```

Expected output:

```text
NAME                                        READY   STATUS    RESTARTS   AGE
ingress-nginx-controller-xxxxxxxxxx-yyyyy   1/1     Running   0          ...
```

Apply the Ingress manifest:

```bash
kubectl apply -f k8s/bonus/ingress.yaml
```

Verify the Ingress:

```bash
kubectl get ingress -n devops-challenge
```

Example output:

```text
NAME           CLASS   HOSTS         ADDRESS        PORTS   AGE
devops-flask   nginx   devops.test   192.168.49.2   80      ...
```

Get the Minikube IP:

```bash
minikube ip
```

Add the following entry to `/etc/hosts`:

```text
192.168.49.2 devops.test
```

The IP must match the output of:

```bash
minikube ip
```

Test the Ingress endpoint:

```bash
curl http://devops.test/
```

Expected output:

```json
{
  "container_id": "devops-flask-xxxxxxxxxx-yyyyy",
  "environment": "production",
  "message": "DevOps Challenge Successful!",
  "status": "Running"
}
```

Test the health endpoint through Ingress:

```bash
curl http://devops.test/health
```

Expected output:

```json
{
  "status": "UP"
}
```

The Ingress forwards HTTP traffic to the internal ClusterIP Service named `devops-flask`.

---

## 18. Evidence / Screenshots

The following evidence was collected for the final submission.

### Project structure

Command:

```bash
tree
```

Alternative command if `tree` is not installed:

```bash
find . -maxdepth 3 -type f | sort
```

This shows the project files and Kubernetes manifests.

### Docker image

Command:

```bash
minikube image ls | grep devops-flask
```

This shows that the Docker image was built inside Minikube.

### Kubernetes resources

Command:

```bash
kubectl get all -n devops-challenge
```

This shows Pods, Service, Deployment, and ReplicaSet.

### ClusterIP Service

Command:

```bash
kubectl get svc -n devops-challenge
```

This shows the required `ClusterIP` Service on port `8080`.

### Required port-forward validation

Command:

```bash
kubectl port-forward -n devops-challenge service/devops-flask 8080:8080
```

This shows local forwarding from `localhost:8080` to the Kubernetes Service.

### Application curl validation

Commands:

```bash
curl http://localhost:8080/
curl http://localhost:8080/health
```

These show that the application responds successfully.

### Observability logs

Command:

```bash
kubectl logs -n devops-challenge deployment/devops-flask --tail=50
```

This shows Gunicorn access logs and demonstrates Kubernetes-native logging.

### NodePort bonus

Commands:

```bash
kubectl get svc -n devops-challenge
curl http://$(minikube ip):30080/
```

These show the optional NodePort Service and successful access through the Minikube node.

### Ingress bonus

Commands:

```bash
kubectl get pods -n ingress-nginx
kubectl get ingress -n devops-challenge
curl http://devops.test/
curl http://devops.test/health
```

These show the Ingress controller, Ingress resource, and successful access through `devops.test`.

---

## 19. Useful Troubleshooting Commands

Check Pods:

```bash
kubectl get pods -n devops-challenge
```

Describe Pods:

```bash
kubectl describe pod -n devops-challenge -l app.kubernetes.io/name=devops-flask
```

Check Services:

```bash
kubectl get svc -n devops-challenge
```

Check Ingress:

```bash
kubectl get ingress -n devops-challenge
```

Check logs:

```bash
kubectl logs -n devops-challenge deployment/devops-flask
```

Check recent events:

```bash
kubectl get events -n devops-challenge --sort-by=.lastTimestamp
```

Restart the Deployment:

```bash
kubectl rollout restart deployment/devops-flask -n devops-challenge
```

---

## 20. Cleanup

Delete the NodePort Service:

```bash
kubectl delete -f k8s/bonus/nodeport-service.yaml
```

Delete the Ingress:

```bash
kubectl delete -f k8s/bonus/ingress.yaml
```

Delete the application namespace and all related resources:

```bash
kubectl delete namespace devops-challenge
```

Stop Minikube:

```bash
minikube stop
```

Delete the Minikube cluster:

```bash
minikube delete
```

---

## 21. Summary

This solution completes the requested challenge by:

- Containerizing the Python Flask application with Docker
- Running the application with Gunicorn
- Running the container as a non-root user
- Deploying the application to Kubernetes with Minikube
- Using a Deployment with two replicas
- Defining resource requests and limits
- Configuring liveness and readiness probes
- Exposing the application internally with a ClusterIP Service
- Validating access through `kubectl port-forward`
- Demonstrating observability through Kubernetes-native logging
- Adding optional NodePort access
- Adding a bonus Ingress configuration using `devops.test`
