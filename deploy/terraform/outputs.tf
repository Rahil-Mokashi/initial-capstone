output "public_ip" {
  value       = aws_instance.demo.public_ip
  description = "Open http://<ip> (or https://<domain> if you set one). The IP changes if the instance is stopped/started."
}

output "instance_id" {
  value       = aws_instance.demo.id
  description = "Use with Session Manager to read the generated demo password: sudo docker logs erp-demo"
}
