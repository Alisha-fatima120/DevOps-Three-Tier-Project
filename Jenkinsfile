pipeline {
    agent any

    options {
        disableConcurrentBuilds()
        timeout(time: 45, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '10'))
    }

    triggers {
        // Jenkins is not reachable from the internet, so GitHub is polled every 5 minutes
        pollSCM('H/5 * * * *')
    }

    environment {
        REGISTRY    = 'alishafatima797'
        TRIVY_IMAGE = 'aquasec/trivy:0.69.3'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                script {
                    env.TAG = sh(script: 'git rev-parse --short=7 HEAD', returnStdout: true).trim()
                }
                sh 'git log -1 --oneline && ls'
                sh 'grep -E "MemAvailable|SwapFree" /proc/meminfo; df -h /var/jenkins_home'
            }
        }

        stage('Build') {
            steps {
                sh '''
                    for tier in frontend backend database; do
                        docker build -t "$REGISTRY/devops-$tier:$TAG" "./$tier"
                    done
                    docker images | grep "$TAG"
                '''
            }
        }

        stage('Test') {
            steps {
                sh 'bash ci/smoke_test.sh "$TAG"'
            }
        }

        stage('Unit Tests') {
            steps {
                sh 'bash ci/unit_test.sh'
            }
            post {
                always {
                    junit testResults: 'unit-reports/junit.xml', allowEmptyResults: true
                }
            }
        }

        stage('SonarQube Analysis') {
            steps {
                withCredentials([string(credentialsId: 'sonarcloud-token', variable: 'SONAR_TOKEN')]) {
                    sh 'bash ci/sonar_scan.sh'
                }
            }
        }

        stage('Security Scan') {
            steps {
                sh 'bash ci/scan.sh "$TAG"'
            }
        }

        stage('Docker Hub Login') {
            steps {
                withCredentials([
                    string(credentialsId: 'dockerhub-username', variable: 'DH_USER'),
                    string(credentialsId: 'dockerhub-token', variable: 'DH_TOKEN')
                ]) {
                    sh 'printf "%s" "$DH_TOKEN" | docker login -u "$DH_USER" --password-stdin'
                }
            }
        }

        stage('Push Images') {
            steps {
                sh '''
                    for tier in frontend backend database; do
                        image="$REGISTRY/devops-$tier"
                        docker tag "$image:$TAG" "$image:latest"
                        docker push "$image:$TAG"
                        docker push "$image:latest"
                    done
                '''
            }
        }

        stage('Deploy') {
            steps {
                sh 'bash ci/deploy.sh "$TAG"'
            }
        }

        stage('Verify') {
            steps {
                sh 'bash ci/verify.sh'
            }
        }

        stage('Selenium Tests') {
            steps {
                sh 'bash ci/selenium_test.sh'
            }
            post {
                always {
                    junit testResults: 'selenium-reports/junit.xml', allowEmptyResults: true
                    archiveArtifacts artifacts: 'selenium-reports/**', allowEmptyArchive: true
                }
            }
        }
    }

    post {
        always {
            sh 'docker logout || true'
            archiveArtifacts artifacts: 'trivy-*.txt', allowEmptyArchive: true
        }
    }
}
